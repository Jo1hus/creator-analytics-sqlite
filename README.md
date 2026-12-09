# Creator Analytics SQLite Starter

Track time-stamped view counts across publishing accounts. Import a normalized CSV into a local SQLite database, then report the latest views and the change since the previous snapshot for each post. Built with SQL, the Python standard library, and a small shell demo.

## Quick start

Use Python 3.10+ with SQLite 3.25+.

~~~sh
sh quickstart.sh ./demo.db
python3 tracker.py --db ./demo.db report --platform youtube > youtube-report.csv
~~~

The demo uses fictional sample data. The report shows 240 views for How Wi-Fi works on YouTube and an increase of 60 since its previous snapshot.

## Import your own data

~~~sh
python3 tracker.py --db ./creator.db init
python3 tracker.py --db ./creator.db import ./snapshots.csv
python3 tracker.py --db ./creator.db report > latest.csv
~~~

The required headers are platform, account, external_id, title, observed_at, and views. Convert your exports to this shape before importing. Use a timestamp with a timezone and keep the same platform, account, and external ID for subsequent snapshots of one post. Reimporting the same post and observation timestamp updates the recorded value. The title is captured on the post's first import. An invalid row rolls back the import.

The change column compares the latest two recorded snapshots. The first snapshot has a blank change. Counts may fall if a platform corrects its totals. Each platform's metrics retain its own definition, so use the platform filter when comparing posts. Spreadsheet-formula-like text is escaped in the exported report.

~~~mermaid
flowchart LR
    CSV["Normalized CSV"] --> Import["Python import"]
    Import --> DB["SQLite snapshot history"]
    DB --> Report["Latest metrics CSV"]
~~~

## Tests

~~~sh
python3 -B -m unittest -v
~~~

[MIT license](LICENSE)
