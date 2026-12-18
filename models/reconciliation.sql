select bucket, count(*) as claims, sum(amount_cents)::bigint as amount_cents
from {{ ref('claim_disposition') }}
group by bucket
