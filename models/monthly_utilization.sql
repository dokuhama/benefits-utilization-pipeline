-- Keep non-users in the denominator; aggregate claims to member-month before joining.
with member_claims as (
    select month, member_id, count(*) as paid_claims, sum(amount_cents) as paid_cents
    from {{ ref('claim_disposition') }}
    where bucket = 'included_paid'
    group by month, member_id
)
select
    e.month, e.region,
    count(*) as eligible_members,
    count(c.member_id) as members_with_paid_claim,
    round(100.0 * count(c.member_id) / count(*), 2) as utilization_pct,
    coalesce(sum(c.paid_claims), 0)::bigint as paid_claims,
    coalesce(sum(c.paid_cents), 0)::bigint as paid_cents
from {{ source('raw', 'raw_eligibility') }} e
left join member_claims c using (month, member_id)
group by e.month, e.region
