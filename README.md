# Inventory Desk box pages

One page per storage box, opened by the QR code on its label.

- Address: `https://brochure-desk.github.io/inventory-desk/<box>/`, for example `/e1/`. Labels are printed with these addresses, so never rename a box folder, this repository or the account.
- `data.json` holds the public item list and `photos/` the public photos. Leave out home locations and serial numbers, and strip photo metadata.
- Run `python3 tools/build.py` after changing either one.
