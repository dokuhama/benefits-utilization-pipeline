select *
from {{ source('raw', 'raw_claim_events') }}
where version < 1 or amount_cents < 0
   or (status = 'paid' and amount_cents = 0)
