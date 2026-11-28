# Overview

Gema Kpop Cloud Inventory tracks physical albums by SKU. Use the terminal menu to register an album, look up its price in Peruvian soles, receive a shipment, record a sale, or review its history. A store owner can trace the current balance back to the deliveries and sales that produced it.

For a first run, add SKU `IVE-01` at PEN 89.90. Receive five copies and sell two. Find should show three copies, and History should show balances of five and three. Try to sell four more copies. The sale should fail and the history should still have two entries. To try deletion, add a second SKU and delete it before recording a movement.

# Cloud Database

The application targets the default Cloud Firestore database in Native mode. The first successful write to each collection creates that collection.

| Document | Fields and purpose |
| --- | --- |
| `products/{SKU}` | Title, artist, price in integer cents, stock and movement count. The uppercase SKU uniquely identifies an album. |
| `movements/{auto-ID}` | Product SKU, signed quantity, resulting balance, sequence and server timestamp. Multiple movements can refer to the same product. |

Receiving and selling update both documents in one transaction. The movement count gives each entry a per-album sequence and prevents deletion of albums with history. A sale that would make stock negative fails before either document changes.

# Development Environment

Python 3.12, Firebase Admin SDK for Python and Google Cloud Firestore. From the project folder, install the dependency in a virtual environment (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

**Cloud run.** In the Firebase console, create or select a project and create its default Firestore database in Native mode. On a machine with Google Cloud CLI, sign in using an account with Firestore data access. Substitute the project ID from the console for `YOUR_PROJECT_ID`.

```powershell
gcloud auth application-default login
$env:GOOGLE_CLOUD_PROJECT = "YOUR_PROJECT_ID"
Remove-Item Env:FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue
.\.venv\Scripts\python main.py
```

The startup line identifies the project and displays `cloud`. Use the Firestore console's Data tab to inspect the documents after receiving stock. The program uses Application Default Credentials.

**Local run.** With Firebase CLI and its supported Java runtime installed, start the Firestore emulator from the project folder:

```powershell
firebase emulators:start --only firestore --project demo-gema
```

From a second PowerShell window in the same folder:

```powershell
$env:FIRESTORE_EMULATOR_HOST = "127.0.0.1:8080"
$env:GOOGLE_CLOUD_PROJECT = "demo-gema"
.\.venv\Scripts\python main.py
```

# Useful Websites

- [Firestore data model](https://firebase.google.com/docs/firestore/data-model)
- [Firestore transactions](https://firebase.google.com/docs/firestore/manage-data/transactions)
- [Firestore emulator connections](https://firebase.google.com/docs/emulator-suite/connect_firestore)
- [Application Default Credentials for local development](https://cloud.google.com/docs/authentication/set-up-adc-local-dev-environment)

# Future Work

- Add a low-stock search to help decide which albums to reorder.
- Paginate movement history for albums with years of sales.
- Add supplier delivery references so a repeated shipment can be detected.
