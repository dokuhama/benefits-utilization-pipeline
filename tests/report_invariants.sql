select *
from {{ ref('monthly_utilization') }}
where members_with_paid_claim > eligible_members
   or paid_claims < members_with_paid_claim
   or utilization_pct not between 0 and 100
