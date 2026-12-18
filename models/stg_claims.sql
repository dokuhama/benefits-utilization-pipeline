-- Exact retransmissions collapse before versioning. Conflicting payloads fail a source test.
with distinct_events as (
    select distinct claim_id, member_id, service_date, amount_cents, status, version
    from {{ source('raw', 'raw_claim_events') }}
)
select * exclude (version)
from distinct_events
qualify row_number() over (partition by claim_id order by version desc) = 1
