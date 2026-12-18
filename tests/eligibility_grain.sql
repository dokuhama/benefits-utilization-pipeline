select month, member_id
from {{ source('raw', 'raw_eligibility') }}
group by month, member_id
having count(*) <> 1
