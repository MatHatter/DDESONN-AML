"""Earlier inputs must survive later rows, same-minute peers and label changes."""
from pathlib import Path
import duckdb
import math

def compute(extra):
    db = duckdb.connect()
    db.execute("""
    CREATE TABLE tx(id INT, ts TIMESTAMP,src VARCHAR,dst VARCHAR,fmt VARCHAR,
                    currency VARCHAR,paid DOUBLE,y INT);
    INSERT INTO tx VALUES
      (1,'2022-09-02 23:59','b','a','ACH','USD',20,0),
      (2,'2022-09-03 00:00','a','b','ACH','USD',20,1);
    """)
    if extra:
        db.execute("""
        UPDATE tx SET y=1-y;
        INSERT INTO tx VALUES
          (3,'2022-09-03 00:00','a','b','ACH','USD',20,1),
          (4,'2022-09-03 00:01','a','b','ACH','USD',20,0);
        """)
    db.execute(Path('python/flow.sql').read_text())
    row = db.sql("FROM flow WHERE id=2")
    return dict(zip(row.columns,row.fetchall()[0]))

a = compute(False)
assert a == compute(True)
assert a['reverse_seen']==1 and a['new_ach']==1
assert a['since_in']==math.log(2) and a['src_ach_in']==math.log(2)
assert a['fan_out']==0 and a['repeated_amount']==0
