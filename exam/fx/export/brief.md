# Export amounts as decimals

Customers download their transactions as a CSV file and open it in a spreadsheet. Today the file shows amounts in cents (`1250`). They want `12.50`.

What Marta agreed with the two customers who asked:

- The export shows every amount as a decimal with two places.
- Storage does not change. Amounts stay integer cents in the database and in every calculation.
- A file that was exported and then imported again gives back exactly the same cents, for every row.
- Accounts that came from the old system still hold some float amounts. They become integer cents when record 18 ends. Until then an export of those accounts cannot be trusted.

Record 12 was written before this brief. It assumes that something already turns cents into decimals for the file. Nothing does yet.
