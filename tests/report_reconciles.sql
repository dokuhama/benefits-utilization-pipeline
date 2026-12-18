with reported as (
    select sum(paid_claims) as claims, sum(paid_cents) as cents
    from {{ ref('monthly_utilization') }}
), disposition as (
    select coalesce(sum(claims) filter (where bucket = 'included_paid'), 0) as claims,
           coalesce(sum(amount_cents) filter (where bucket = 'included_paid'), 0) as cents,
           sum(claims) as all_claims
    from {{ ref('reconciliation') }}
)
select *
from reported cross join disposition
where reported.claims is distinct from disposition.claims
   or reported.cents is distinct from disposition.cents
   or disposition.all_claims is distinct from (
       select count(distinct claim_id) from {{ source('raw', 'raw_claim_events') }}
   )
