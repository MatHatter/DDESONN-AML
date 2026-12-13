-- Timestamps have minute resolution. Exclude all simultaneous transactions.
CREATE TEMP TABLE recent AS
WITH events AS (
 SELECT id,ts,src acct,dst peer,1 outgoing,fmt FROM tx
 UNION ALL SELECT id,ts,dst,src,0,fmt FROM tx
), counts AS (
 SELECT id,outgoing,
 count(DISTINCT peer) FILTER(outgoing=1) OVER w senders_out,
 count(DISTINCT peer) FILTER(outgoing=0) OVER w recipients_in,
 count(*) FILTER(outgoing=1 AND fmt='ACH') OVER w ach_out,
 count(*) FILTER(outgoing=0 AND fmt='ACH') OVER w ach_in,
 max(ts) FILTER(outgoing=0 AND fmt='ACH') OVER w last_in,
 max(ts) FILTER(outgoing=1 AND fmt='ACH') OVER w last_out,ts
 FROM events WINDOW w AS (PARTITION BY acct ORDER BY ts
 RANGE BETWEEN INTERVAL 24 HOURS PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING)
)
SELECT id,ln(1+max(senders_out) FILTER(outgoing=1)) fan_out,
 ln(1+max(recipients_in) FILTER(outgoing=0)) fan_in,
 ln(1+max(ach_out) FILTER(outgoing=1)) src_ach_out,
 ln(1+max(ach_in) FILTER(outgoing=1)) src_ach_in,
 ln(1+max(ach_out) FILTER(outgoing=0)) dst_ach_out,
 ln(1+max(ach_in) FILTER(outgoing=0)) dst_ach_in,
 ln(1+coalesce(max(date_diff('minute',last_in,ts)) FILTER(outgoing=1),1441)) since_in,
 ln(1+coalesce(max(date_diff('minute',last_out,ts)) FILTER(outgoing=0),1441)) since_out
FROM counts GROUP BY id;

CREATE TEMP TABLE hist AS
SELECT id,day(ts) d,ts,src,dst,fmt,currency,paid,
 count(*) OVER pair pair_n,
 count(*) OVER sw src_n, count(*) OVER dw dst_n,
 avg(ln(1+paid)) OVER sw src_mean,avg(ln(1+paid)) OVER dw dst_mean,
 count(*) OVER exact_amount same_amount
FROM tx WINDOW
 pair AS (PARTITION BY src,dst,fmt ORDER BY ts RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING),
 sw AS (PARTITION BY src,fmt,currency ORDER BY ts RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING),
 dw AS (PARTITION BY dst,fmt,currency ORDER BY ts RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING),
 exact_amount AS (PARTITION BY src,currency,paid ORDER BY ts RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING);

CREATE TEMP TABLE flow AS
WITH reverse_edges AS (
 SELECT dst,src,min(ts) first_time FROM tx GROUP BY dst,src
)
SELECT h.id,h.d,r.* EXCLUDE(id),ln(1+pair_n) previous_pair,
 ln(1+src_n) sender_format, ln(1+dst_n) receiver_format,
 coalesce(ln(1+paid)-src_mean,0) sender_deviation,
 coalesce(ln(1+paid)-dst_mean,0) receiver_deviation,
 (same_amount>0)::int repeated_amount,
 coalesce(e.first_time<h.ts,false)::int reverse_seen,
 (pair_n=0 AND h.fmt='ACH')::int new_ach,
 (pair_n=0 AND src_n>0 AND dst_n>0)::int new_relationship
FROM hist h JOIN recent r USING(id)
LEFT JOIN reverse_edges e ON e.dst=h.src AND e.src=h.dst
WHERE h.ts >= '2022-09-03';
