# Product brief: help new customers place a second order

**Problem.** Only 40.7% of new customers order again within 90 days. Once they place a second order, 59.2% order again, so the first repeat is the weakest step.

**Who it is for.** Customers with one order, starting with small first orders (33.2% repeat, against 48.3% for the largest).

**Idea.** Send two reminders, on day 20 and day 40, if the customer has not ordered again. By day 22 only a quarter of the 90-day repeaters have come back, and by day 41 half have, so both dates still leave most of the opportunity open.

**What the customer sees**

- The items from the first order, with a one-tap reorder.
- One suggestion that goes with them.
- A clear way to stop the reminders.

**How we will know it worked**

| Metric | Role |
| --- | --- |
| Second order within 90 days | Main success metric |
| Second order within 30 days | Early signal |
| Reminder opt-outs, refunds | Must not get worse |

**Test plan.** Split new customers 50/50 at random between reminders and no reminders. Detecting a 5-point lift (40.7% to 45.7%) needs 1,540 customers per group, about 10 months at this store's 304 new customers a month. A 10-point lift needs 389 per group, about 2.6 months. Both need 90 more days for the last customers to finish.

**Recommendation.** Ten months is too long to wait. Test one bold version that could plausibly move the rate by 10 points, and do not run several small variants.

**Open questions**

- Why do people not return: price, product, delivery, or no need yet? Five to ten customer calls should come before the build.
- Would reminders only bring forward orders that would have come anyway? The 90-day metric catches part of this.
