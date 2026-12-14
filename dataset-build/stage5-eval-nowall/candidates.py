"""Per-task, harness-owned candidate snapshots and single-use feedback reservations."""
import hashlib
import json
import re
import secrets
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

FILES = ('dut.spice', 'params.cir')


class Denied(ValueError):
    pass


def db_path(work):
    return work.parent / ('.' + work.name + '-candidates.sqlite')


def files(work):
    pair = []
    for name in FILES:
        path = work/name
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise Denied(f'missing or invalid {name}')
        pair.append(path.read_bytes())
    return tuple(pair)


def digest(pair):
    h = hashlib.sha256()
    for data in pair:
        h.update(len(data).to_bytes(8, 'big'))
        h.update(data)
    return h.hexdigest()


def validate(pair):
    # Agent input is a DUT/sizing include, never an executable simulator deck.
    for data in pair:
        if not data.strip() or len(data) > 1_000_000:
            raise Denied('empty or oversized netlist')
        for line in data.decode('ascii').splitlines():
            line = line.strip()
            if not line or line.startswith('*'):
                continue
            head = line.split()[0].lower()
            if not (head in ('.param', '.subckt', '.ends', '+') or
                    re.fullmatch(r'[rcxvimdqlb][a-z0-9_.-]*', head)):
                raise Denied('card outside DUT/sizing contract')
            if not re.fullmatch(r"[A-Za-z0-9 \t_.'{}()=+*/,-]+", line):
                raise Denied('unsupported character in electrical statement')


def initialize(work, condition, limit, circuit):
    if condition not in ('A','B','C') or type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError('invalid task budget')
    pair = files(work)
    validate(pair)
    path = db_path(work)
    path.unlink(missing_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
        CREATE TABLE task(condition, cap INTEGER, circuit, closed INTEGER DEFAULT 0);
        CREATE TABLE candidate(id INTEGER PRIMARY KEY, hash TEXT UNIQUE, dut BLOB, params BLOB);
        CREATE TABLE broker_diagnosis(candidate INTEGER PRIMARY KEY, record TEXT);
        CREATE TABLE call(candidate INTEGER PRIMARY KEY, ticket TEXT UNIQUE, state, result);
        CREATE TABLE event(seq INTEGER PRIMARY KEY, action, candidate, hash, detail, time_utc DEFAULT CURRENT_TIMESTAMP);
        """)
        db.execute('INSERT INTO task(condition,cap,circuit) VALUES(?,?,?)', (condition, limit, circuit))
        db.execute('INSERT INTO candidate VALUES(0,?,?,?)', (digest(pair), *pair))
    path.chmod(0o600)


@contextmanager
def transaction(work):
    with closing(sqlite3.connect(db_path(work).resolve().as_uri()+'?mode=rw', uri=True)) as db:
        db.execute('BEGIN IMMEDIATE')
        try:
            yield db
        except Denied:
            db.commit()  # retain rejection evidence
            raise
        else:
            db.commit()


def event(db, action, number, key, detail):
    db.execute('INSERT INTO event(action,candidate,hash,detail) VALUES(?,?,?,?)',
               (action, number, key, detail))


def deny(db, number, key, reason):
    event(db, 'denied', number, key, reason)
    raise Denied(reason)


def register(db, pair, explicit):
    key = digest(pair)
    if db.execute('SELECT closed FROM task').fetchone()[0]:
        deny(db, None, key, 'task closed')
    current, previous = db.execute('SELECT id,hash FROM candidate ORDER BY id DESC LIMIT 1').fetchone()
    if key == previous and not explicit:
        return current, key
    if db.execute('SELECT 1 FROM candidate WHERE hash=?', (key,)).fetchone():
        deny(db, current, key, 'candidate content already registered')
    cap, = db.execute('SELECT cap FROM task').fetchone()
    if current >= cap:
        deny(db, current, key, 'candidate budget exhausted')
    try:
        validate(pair)
    except (Denied, UnicodeError) as exc:
        deny(db, current, key, str(exc))
    number = current+1
    db.execute('INSERT INTO candidate VALUES(?,?,?,?)', (number, key, *pair))
    event(db, 'submitted', number, key, '')
    return number, key


def submit(work, pair, diagnosis=None):
    with transaction(work) as db:
        number, key = register(db, pair, True)
        for name, data in zip(FILES, pair):
            (work/name).write_bytes(data)
        if diagnosis is not None:
            with (work/'diagnosis.jsonl').open('a') as f:
                f.write(json.dumps(diagnosis)+'\n')
        return number, key


def submit_from_broker(work, pair, diagnosis):
    """Publish the pair and its diagnosis in one SQLite transaction."""
    record = json.dumps(diagnosis, allow_nan=False)
    with transaction(work) as db:
        number, key = register(db, pair, True)
        db.execute('INSERT INTO broker_diagnosis VALUES(?,?)', (number, record))
        return number, key


def reserve(work, submitted=False):
    with transaction(work) as db:
        condition, cap, _ = db.execute('SELECT condition,cap,circuit FROM task').fetchone()
        if condition == 'A':
            deny(db, None, None, 'condition A has no simulation access')
        used, = db.execute('SELECT COUNT(*) FROM call').fetchone()
        if used >= cap:
            deny(db, None, None, 'task simulation budget exhausted')
        if submitted:
            if db.execute('SELECT closed FROM task').fetchone()[0]:
                deny(db, None, None, 'task closed')
            number, key = db.execute('SELECT id,hash FROM candidate ORDER BY id DESC LIMIT 1').fetchone()
        else:
            number, key = register(db, files(work), False)
        if db.execute('SELECT 1 FROM call WHERE candidate=?',(number,)).fetchone():
            deny(db, number, key, 'simulation budget exhausted for task or candidate')
        ticket = secrets.token_hex(24)
        db.execute("INSERT INTO call(candidate,ticket,state) VALUES(?,?,'reserved')", (number, ticket))
        event(db, 'simulation reserved', number, key, '')
        # Compatibility display only. Authorization always comes from the database.
        (work/'.budget.json').write_text(json.dumps(dict(calls=used+1,max=cap,condition=condition)))
        return condition, used+1, cap, ticket


def claim(work, ticket):
    with transaction(work) as db:
        row = db.execute("""SELECT c.id,c.hash,c.dut,c.params,t.circuit FROM candidate c
                          JOIN call ON call.candidate=c.id CROSS JOIN task t
                          WHERE ticket=? AND state='reserved' AND t.condition!='A'""",(ticket,)).fetchone()
        if row is None:
            deny(db, None, None, 'missing or spent simulation reservation')
        db.execute("UPDATE call SET state='running' WHERE ticket=?", (ticket,))
        return row[2:]


def finish(work, ticket, state, result=None):
    with transaction(work) as db:
        db.execute('UPDATE call SET state=?,result=? WHERE ticket=? AND state IN (\'running\',\'reserved\')',
                   (state,json.dumps(result,allow_nan=False),ticket))


def snapshot(work):
    with transaction(work) as db:
        number,key,dut,params = db.execute('SELECT * FROM candidate ORDER BY id DESC LIMIT 1').fetchone()
        calls, = db.execute('SELECT COUNT(*) FROM call').fetchone()
        return number, key, (dut,params), calls


def publish_file(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            Path(tmp.name).replace(path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def final_submission(work):
    # The broker never edits public files. Project its committed records into the
    # scoring archive after the agent exits. Legacy adapters still edit local files.
    with transaction(work) as db:
        records = list(db.execute('SELECT record FROM broker_diagnosis ORDER BY candidate'))
        if records:
            dut, params = db.execute('SELECT dut,params FROM candidate ORDER BY id DESC LIMIT 1').fetchone()
            for name, data in zip(FILES, (dut, params)):
                publish_file(work/name, data)
            publish_file(work/'diagnosis.jsonl', ''.join(record+'\n' for record, in records).encode())
    number, key, pair, calls = snapshot(work)
    try:
        if digest(files(work)) != key:
            raise Denied('unsubmitted candidate at termination')
    except Denied as exc:
        with transaction(work) as db:
            deny(db, number, None, str(exc))
    return number, key, pair, calls

def close_task(work):
    with transaction(work) as db:
        db.execute('UPDATE task SET closed=1')
        db.execute("UPDATE call SET state='interrupted' WHERE state IN ('reserved','running')")
    return history(work)


def history(work):
    with transaction(work) as db:
        db.row_factory = sqlite3.Row
        condition, cap = db.execute('SELECT condition,cap FROM task').fetchone()
        calls = [dict(row) for row in db.execute('SELECT candidate,state,result FROM call ORDER BY rowid')]
        for call in calls:
            if call['result'] is not None:
                call['result'] = json.loads(call['result'])
        snapshots = [dict(r) for r in db.execute('SELECT id,hash FROM candidate ORDER BY id')]
        return dict(condition=condition, max_candidates=cap, max_simulations=0 if condition=='A' else cap,
                    initial_id=0, last_accepted=snapshots[-1]['id'], candidates=snapshots, calls=calls,
                    events=[dict(r) for r in db.execute('SELECT * FROM event ORDER BY seq')])
