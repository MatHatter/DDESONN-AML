CREATE OR REPLACE TABLE behavior AS
WITH events AS (
 SELECT id,ts,src acct,1 outgoing FROM tx UNION ALL
 SELECT id,ts,dst,0 FROM tx
), flows AS (
 SELECT id,outgoing,
 count(*) filter(outgoing=1) over w sent,
 count(*) filter(outgoing=0) over w got
 FROM events WINDOW w AS (PARTITION BY acct ORDER BY ts
 RANGE BETWEEN INTERVAL 24 HOURS PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING)
)
SELECT id, max(sent) filter(outgoing=1) sent, max(got) filter(outgoing=1) got,
 max(got) filter(outgoing=0) dst_got FROM flows GROUP BY id;
CREATE OR REPLACE TABLE features AS
WITH history AS (
 SELECT *, sum(paid) over (PARTITION BY src,currency ORDER BY ts
 RANGE BETWEEN INTERVAL 7 DAYS PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING) total,
 count(*) over (PARTITION BY src,dst ORDER BY ts
 RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 MICROSECOND PRECEDING) prior
 FROM tx
)
SELECT id, day(ts) d, y, ln(1+paid) amount, interbank::int interbank,
 (src=dst)::int self_transfer, (currency<>received)::int fx,
 ln(1+sent) sent24, ln(1+got) got24, ln(1+dst_got) dst24,
 ln(1+got)-ln(1+sent) flow, ln(1+coalesce(total,0)) volume7, ln(1+prior) repeats,
 fmt,currency,
 ln(1+coalesce(a.indeg,0)) deg_a_in, ln(1+coalesce(a.outdeg,0)) deg_a_out,
 ln(1+coalesce(b.indeg,0)) deg_b_in, ln(1+coalesce(b.outdeg,0)) deg_b_out,
 ln(1+coalesce(a.size,0)) lou_a, ln(1+coalesce(b.size,0)) lou_b,
 coalesce(a.community=b.community,false)::int lou_same
FROM history JOIN behavior USING(id) LEFT JOIN graph a ON src=a.account
LEFT JOIN graph b ON dst=b.account WHERE ts>='2022-09-03' ORDER BY ts,id;
