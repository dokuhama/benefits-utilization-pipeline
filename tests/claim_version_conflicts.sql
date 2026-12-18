with distinct_events as (
    select distinct claim_id, member_id, service_date, amount_cents, status, version
    from {{ source('raw', 'raw_claim_events') }}
)
select claim_id, version
from distinct_events
group by claim_id, version
having count(*) > 1
