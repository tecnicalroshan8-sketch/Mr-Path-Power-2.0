import os, sqlite3, secrets, datetime, shutil
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template, flash, abort

BASE=os.path.dirname(os.path.abspath(__file__))
DB=os.environ.get('DATABASE_PATH', os.path.join(BASE,'mr_path_power.db'))
os.makedirs(os.path.dirname(DB) or BASE, exist_ok=True)
if not os.path.exists(DB):
    shutil.copy2(os.path.join(BASE, 'mr_path_power.db'), DB)
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
ADMIN_USER=os.environ.get('ADMIN_USERNAME','admin')
ADMIN_PASS=os.environ.get('ADMIN_PASSWORD','123')

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def login_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if not session.get('ok'): return redirect(url_for('login'))
        return fn(*a,**kw)
    return wrapper

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        if request.form.get('username')==ADMIN_USER and request.form.get('password')==ADMIN_PASS:
            session['ok']=True; return redirect(url_for('home'))
        flash('Login details galat hain / Invalid login details')
    return render_template('login.html')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))

@app.route('/')
@login_required
def home():
    with conn() as c:
        counts={t:c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ['patients','doctors','tests','entries']}
        recent=c.execute('''SELECT e.id,e.entry_date,e.total,e.paid,e.status,p.name patient FROM entries e JOIN patients p ON p.id=e.patient_id ORDER BY e.id DESC LIMIT 12''').fetchall()
        tests=c.execute('SELECT id,name,department,price FROM tests ORDER BY name LIMIT 500').fetchall()
        patients=c.execute('SELECT id,name,mobile,age,sex FROM patients ORDER BY id DESC LIMIT 500').fetchall()
        doctors=c.execute('SELECT id,name FROM doctors ORDER BY name').fetchall()
    return render_template('home.html',counts=counts,recent=recent,tests=tests,patients=patients,doctors=doctors,today=datetime.date.today().isoformat())

@app.route('/patient',methods=['POST'])
@login_required
def add_patient():
    f=request.form
    if not f.get('name','').strip(): flash('Patient name required'); return redirect(url_for('home'))
    with conn() as c: c.execute('INSERT INTO patients(name,age,sex,mobile,address,doctor,created) VALUES(?,?,?,?,?,?,?)',(f['name'].strip(),f.get('age'),f.get('sex'),f.get('mobile'),f.get('address'),f.get('doctor'),datetime.datetime.now().isoformat(timespec='minutes')))
    flash('Patient saved'); return redirect(url_for('home'))

@app.route('/doctor',methods=['POST'])
@login_required
def add_doctor():
    f=request.form
    try:
        with conn() as c: c.execute('INSERT INTO doctors(name,phone,address) VALUES(?,?,?)',(f['name'].strip(),f.get('phone'),f.get('address')))
        flash('Doctor saved')
    except sqlite3.IntegrityError: flash('Doctor already exists')
    return redirect(url_for('home'))

@app.route('/test',methods=['POST'])
@login_required
def add_test():
    f=request.form
    if not f.get('name','').strip(): flash('Test name required'); return redirect(url_for('home'))
    try:
        with conn() as c: c.execute('INSERT INTO tests(name,department,specimen,result_type,unit,ref_range,price,note) VALUES(?,?,?,?,?,?,?,?)',(f['name'].strip(),f.get('department'),f.get('specimen'),f.get('result_type','Quantitative'),f.get('unit'),f.get('ref_range'),float(f.get('price') or 0),f.get('note')))
        flash('Test added')
    except sqlite3.IntegrityError: flash('Test name already exists')
    return redirect(url_for('home'))

@app.route('/order',methods=['POST'])
@login_required
def add_order():
    f=request.form; pids=f.getlist('test_id')
    if not f.get('patient_id') or not pids: flash('Patient aur kam se kam ek test select karein'); return redirect(url_for('home'))
    with conn() as c:
        cur=c.execute('INSERT INTO entries(patient_id,entry_date,total,paid,status) VALUES(?,?,?,?,?)',(int(f['patient_id']),datetime.date.today().isoformat(),0,float(f.get('paid') or 0),'Pending'))
        eid=cur.lastrowid; total=0
        for tid in pids:
            t=c.execute('SELECT * FROM tests WHERE id=?',(tid,)).fetchone()
            if t:
                total+=float(t['price'] or 0)
                c.execute('INSERT INTO entry_tests(entry_id,test_id,test_name,result,unit,ref_range,price) VALUES(?,?,?,?,?,?,?)',(eid,t['id'],t['name'],'',t['unit'],t['ref_range'],t['price']))
                pars=c.execute('SELECT parameter,unit,ref_range,method,formula FROM test_parameters WHERE test_id=? ORDER BY sort_order,id',(t['id'],)).fetchall()
                for p in pars: c.execute('INSERT INTO entry_test_parameters(entry_test_id,parameter,result,unit,ref_range,method,formula) VALUES(?,?,?,?,?,?,?)',(c.execute('SELECT last_insert_rowid()').fetchone()[0],p['parameter'],'',p['unit'],p['ref_range'],p['method'],p['formula']))
        c.execute('UPDATE entries SET total=?,status=? WHERE id=?',(total,'Paid' if float(f.get('paid') or 0)>=total and total>0 else 'Pending',eid))
    return redirect(url_for('edit_order',eid=eid))

@app.route('/order/<int:eid>',methods=['GET','POST'])
@login_required
def edit_order(eid):
    with conn() as c:
        if request.method=='POST':
            for et in c.execute('SELECT id FROM entry_tests WHERE entry_id=?',(eid,)).fetchall():
                result=request.form.get('result_'+str(et['id']),'')
                c.execute('UPDATE entry_tests SET result=? WHERE id=?',(result,et['id']))
                for ep in c.execute('SELECT id FROM entry_test_parameters WHERE entry_test_id=?',(et['id'],)).fetchall():
                    c.execute('UPDATE entry_test_parameters SET result=? WHERE id=?',(request.form.get('param_'+str(ep['id']),''),ep['id']))
            paid=float(request.form.get('paid') or 0); total=c.execute('SELECT total FROM entries WHERE id=?',(eid,)).fetchone()['total']
            c.execute('UPDATE entries SET paid=?,status=? WHERE id=?',(paid,'Paid' if paid>=total else 'Pending',eid))
            flash('Results saved')
        entry=c.execute('SELECT e.*,p.name patient,p.age,p.sex,p.mobile,p.address,p.doctor FROM entries e JOIN patients p ON p.id=e.patient_id WHERE e.id=?',(eid,)).fetchone()
        if not entry: abort(404)
        tests=c.execute('SELECT * FROM entry_tests WHERE entry_id=?',(eid,)).fetchall()
        params={x['id']:c.execute('SELECT * FROM entry_test_parameters WHERE entry_test_id=?',(x['id'],)).fetchall() for x in tests}
    return render_template('order.html',entry=entry,tests=tests,params=params)

@app.route('/report/<int:eid>')
@login_required
def report(eid):
    with conn() as c:
        entry=c.execute('SELECT e.*,p.name patient,p.age,p.sex,p.mobile,p.doctor FROM entries e JOIN patients p ON p.id=e.patient_id WHERE e.id=?',(eid,)).fetchone()
        if not entry: abort(404)
        tests=c.execute('SELECT * FROM entry_tests WHERE entry_id=?',(eid,)).fetchall()
        params={x['id']:c.execute('SELECT * FROM entry_test_parameters WHERE entry_test_id=?',(x['id'],)).fetchall() for x in tests}
        settings={x['key']:x['value'] for x in c.execute('SELECT * FROM settings').fetchall()}
    return render_template('report.html',entry=entry,tests=tests,params=params,settings=settings)

@app.route('/health')
def health(): return {'status':'ok','app':'MR PATH POWER'}

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=False)
