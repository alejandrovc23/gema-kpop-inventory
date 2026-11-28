"""Album catalog and stock ledger backed by Cloud Firestore."""
import os
import re
from decimal import Decimal

import firebase_admin
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter


def connect():
    """Use anonymous credentials locally and Firebase Admin credentials in the cloud."""
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project:
        raise ValueError("Set GOOGLE_CLOUD_PROJECT to the target project ID.")
    if os.environ.get("FIRESTORE_EMULATOR_HOST"):
        from google.auth.credentials import AnonymousCredentials
        return firestore.Client(project=project, credentials=AnonymousCredentials())
    app = firebase_admin.initialize_app(options={"projectId": project})
    return firestore.client(app)


def product_ref(db, sku):
    """Normalize SKU case and reject characters that could create nested paths."""
    key = sku.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,39}", key):
        raise ValueError("Use 1–40 letters, digits or hyphens for the SKU.")
    return db.collection("products").document(key)


def price_cents(text):
    """Convert a decimal price to whole cents without binary floating-point rounding."""
    if not re.fullmatch(r"[0-9]{1,8}(\.[0-9]{1,2})?", text.strip()):
        raise ValueError("Enter a nonnegative price with at most two decimal places.")
    return int(Decimal(text.strip()) * 100)


def create_product(ref, title, artist, price):
    """Create a new SKU at zero stock and preserve existing products on duplicate input."""
    if not title.strip() or not artist.strip():
        raise ValueError("Title and artist are required.")
    ref.create({
        "title": title.strip(), "artist": artist.strip(), "price_cents": price,
        "stock": 0, "movement_count": 0,
    })


def read_product(ref, transaction=None):
    """Read the album or report a missing SKU before using its fields."""
    snapshot = ref.get(transaction=transaction)
    if not snapshot.exists:
        raise ValueError(f"Unknown SKU: {ref.id}")
    return snapshot.to_dict()


def set_price(ref, price):
    """Change the price of an existing album without modifying its balance."""
    ref.update({"price_cents": price})


@firestore.transactional
def record_movement(transaction, ref, movement, delta):
    """Commit the balance and ledger entry together, checking stock on each retry."""
    product = read_product(ref, transaction)
    balance = product["stock"] + delta
    if delta == 0 or balance < 0 or balance > 2**63 - 1:
        raise ValueError("Movement would produce an invalid stock balance.")
    sequence = product["movement_count"] + 1
    transaction.create(movement, {
        "sku": ref.id, "delta": delta, "balance": balance, "sequence": sequence,
        "recorded_at": firestore.SERVER_TIMESTAMP,
    })
    transaction.update(ref, {"stock": balance, "movement_count": sequence})
    return balance


def history(db, ref):
    """Filter by the related SKU and sort by the committed movement sequence."""
    read_product(ref)
    query = db.collection("movements").where(filter=FieldFilter("sku", "==", ref.id))
    return sorted((entry.to_dict() for entry in query.stream()), key=lambda row: row["sequence"])


@firestore.transactional
def delete_unused(transaction, ref):
    """Reject deletion after any movement, including when the balance returns to zero."""
    product = read_product(ref, transaction)
    if product["movement_count"]:
        raise ValueError("This SKU has movement history and must be retained.")
    transaction.delete(ref)
