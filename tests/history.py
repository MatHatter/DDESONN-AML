"""Verify that peers, later transactions and labels cannot change earlier features."""
import math
from pathlib import Path
import duckdb

db = duckdb.connect()
db.execute("""
CREATE TABLE graph(account VARCHAR, indeg INT,outdeg INT,community INT,size INT);
CREATE TABLE tx(id INT, ts TIMESTAMP, src VARCHAR, dst VARCHAR,
                paid DOUBLE,currency VARCHAR,received VARCHAR,fmt VARCHAR,
                interbank BOOLEAN,y INT);
INSERT INTO tx VALUES
(1,'2022-09-02 12:00','a','b',10,'USD','USD','ACH',true,0),
(2,'2022-09-03 12:00','a','b',20,'USD','USD','ACH',true,1);
""")
def row():
    db.execute(Path('python/history.sql').read_text())
    return db.sql("SELECT * EXCLUDE(y) FROM features WHERE id=2").fetchall()[0]

before = row()
assert before[6] == math.log(2) and before[10] == math.log(11)
db.execute("""
UPDATE tx SET y=1-y;
INSERT INTO tx VALUES
(3,'2022-09-03 12:00','a','b',99,'USD','USD','ACH',true,0),
(4,'2022-09-04 12:00','a','b',75,'USD','USD','ACH',true,1);
""")
assert before == row()
