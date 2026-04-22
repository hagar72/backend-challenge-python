## Fixing booking issue:
The original condition was check only if the check-in date is matching the booking date which fails to check if a different range was submitted within the same booking range.
The condition is updated to check if the stay dates exist with in the same range of already booked unit

## Creating new extend booking API
The Api accepts booking module and change the check-in date and the number of nights to stay.

Test case was added to test the success of extending a booking.