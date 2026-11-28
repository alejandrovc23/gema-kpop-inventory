"""Interactive inventory menu. Run with python main.py."""
import os
import sys

from google.api_core.exceptions import AlreadyExists, GoogleAPICallError, NotFound
from google.auth.exceptions import GoogleAuthError

import inventory as stock


def execute(db, choice):
    """Collect the inputs for a menu action and display the committed result."""
    ref = stock.product_ref(db, input("SKU: "))
    if choice == "1":
        title = input("Album title: ")
        artist = input("Artist: ")
        price = stock.price_cents(input("Price (PEN): "))
        stock.create_product(ref, title, artist, price)
        print(f"Created {ref.id} with zero copies.")
    elif choice == "2":
        product = stock.read_product(ref)
        soles, cents = divmod(product["price_cents"], 100)
        print(f"{ref.id} | {product['artist']} | {product['title']}")
        print(f"PEN {soles}.{cents:02d} | Stock: {product['stock']}")
    elif choice == "3":
        price = stock.price_cents(input("New price (PEN): "))
        stock.set_price(ref, price)
        print("Price updated.")
    elif choice in ("4", "5"):
        quantity = int(input("Number of copies: "))
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
        delta = quantity if choice == "4" else -quantity
        movement = db.collection("movements").document()
        balance = stock.record_movement(db.transaction(), ref, movement, delta)
        print(f"Recorded {delta:+d} copies. Stock: {balance}")
    elif choice == "6":
        rows = stock.history(db, ref)
        if not rows:
            print("No movements recorded.")
        for row in rows:
            print(f"{row['recorded_at']} | {row['delta']:+d} | Stock: {row['balance']}")
    elif input(f"Type {ref.id} to delete: ").strip() == ref.id:
        stock.delete_unused(db.transaction(), ref)
        print("Unused product deleted.")
    else:
        print("Deletion cancelled.")


def main():
    """Run until quit, allowing the operator to recover from a bad entry."""
    db = stock.connect()
    mode = "emulator" if os.getenv("FIRESTORE_EMULATOR_HOST") else "cloud"
    print(f"Gema Kpop Inventory | {db.project} | {mode}")
    while True:
        print("\n1 Add   2 Find   3 Price   4 Receive   5 Sell   6 History   7 Delete   0 Quit")
        choice = input("> ").strip()
        if choice == "0":
            return
        if choice not in {"1", "2", "3", "4", "5", "6", "7"}:
            print("Choose a number from 0 to 7.")
            continue
        try:
            execute(db, choice)
        except AlreadyExists:
            print("That SKU already exists.")
        except NotFound:
            print("Unknown SKU.")
        except (ValueError, GoogleAPICallError, GoogleAuthError) as error:
            print(f"Action failed: {error}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInventory closed.")
    except (ValueError, GoogleAuthError) as error:
        sys.exit(str(error))
