# The dispatcher

A script runs at 07:00 every working day.

- It reads `orders.json`. It takes every order that has `"released": true`, is not `completed`, and whose `after` orders are all `completed`.
- It copies those orders to `snapshots/<date>.json`. Each bench works its order from the snapshot that day. Benches work at the same time and do not talk to each other.
- An order that is in a snapshot cannot be recalled, and the benches never see a later change to it in `orders.json`.
- An order becomes `completed` when the bench files what its `evidence` field asks for. An order with no `evidence` is never completed.
- Only Odile, the head conservator, sets `released`. She does it on Thursdays, after reading the orders.
- Order ids are `R-` and a number. A new order takes a number higher than every existing one.
