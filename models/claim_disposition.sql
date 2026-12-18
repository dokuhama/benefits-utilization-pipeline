-- Preserve one disposition per latest claim; quarantined claims remain visible.
select
    c.*,
    date_trunc('month', c.service_date)::date as month,
    e.region,
    case
        when c.status = 'reversed' then 'reversed'
        when c.status = 'denied' then 'denied'
        when e.member_id is null then 'no_matching_eligibility'
        else 'included_paid'
    end as bucket
from {{ ref('stg_claims') }} c
left join {{ source('raw', 'raw_eligibility') }} e
    on e.member_id = c.member_id
   and e.month = date_trunc('month', c.service_date)::date
