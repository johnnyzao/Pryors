# Online progress

## Most wanted by cash balance

The online police file shows the first alias from the service's top ten on the existing progress refresh (20 seconds). The JSON field `ranking` contains alias, tag and money. The historical database column `credits` is the wallet in money. There is no conversion or separate currency. Fame, offences, sales totals and temporary police pursuit have no weight.

Only positive balances with a match visit or save in the current UTC calendar quarter qualify. Closing the visit retains its timestamp. Existing closed visits whose timestamps were cleared by older servers qualify on the next visit. Equal balances use stable player ID order. A quarter change clears eligibility without touching accounts. The newspaper reads the same ordered snapshot for the headline and all ten places. A response older than 45 seconds is unavailable. The 20-second refresh only reprints the sheet when the standings change.


### Leader portrait

The match server includes the validated Street packet on the first save with an appearance and on changes. Existing players without a packet get a portrait after their next online visit. Closing a visit and burning a file preserve the last appearance. The service reads the leader and their packet in one ranking query and returns only the leader's packet as `portrait`. The client uses the police mugshot renderer, with no camera feed or player-supplied image. If the packet is missing, the cover still prints the correct alias and balance. A change of appearance alone updates the cover.
