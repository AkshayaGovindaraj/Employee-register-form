from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
import os
from werkzeug.utils import secure_filename
from flask import session


app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'logindb_new'

mysql = MySQL(app)
@app.route('/')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cur.execute("SELECT * FROM login_new WHERE Email=%s AND BINARY password=%s", (email, password))
        user = cur.fetchone()
        cur.close()

        if user:
            full_name = f"{user['First Name']} {user['Last Name']}"
            session['user_name'] = full_name
            flash("✅ Login successful!", "success")
            return redirect(url_for('welcome'))
        else:
            flash("❌ Invalid email or password!", "danger")
            return redirect(url_for('login'))

    return render_template('login.html')
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fname = request.form['fname']
        lname = request.form['lname']
        dob = request.form['dob']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm']

        if password != confirm:
            flash("⚠️ Passwords do not match!", "warning")
            return redirect(url_for('register'))

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM login_new WHERE Email=%s", (email,))
        existing_user = cur.fetchone()

        if existing_user:
            flash("⚠️ Email already registered!", "warning")
        else:
            cur.execute("""
                INSERT INTO login_new (`First Name`, `Last Name`, `DOB`, Email, password)
                VALUES (%s, %s, %s, %s, %s)
            """, (fname, lname, dob, email, password))

            mysql.connection.commit()
            flash("✅ Registration successful!", "success")

        cur.close()
        return redirect(url_for('login'))

    return render_template('register.html')
@app.route('/passform', methods=['GET', 'POST'])
def passform():
    if request.method == 'POST':
        email = request.form.get('email')
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not email or not old_password or not new_password or not confirm_password:
            flash("⚠️ Please fill in all fields!", "warning")
            return redirect(url_for('passform'))

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM login_new WHERE Email=%s AND BINARY password=%s", (email, old_password))
        user = cur.fetchone()

        if not user:
            flash("❌ Incorrect email or old password!", "danger")
            cur.close()
            return redirect(url_for('passform'))

        if new_password != confirm_password:
            flash("⚠️ New password and confirm password do not match!", "warning")
            cur.close()
            return redirect(url_for('passform'))

        cur.execute("UPDATE login_new SET password=%s WHERE Email=%s", (new_password, email))
        mysql.connection.commit()
        cur.close()

        flash("✅ Password updated successfully!", "success")
        return redirect(url_for('login'))

    return render_template('passform.html')
@app.route('/welcome')
def welcome():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("""
        SELECT Sno, `Department Name`, Name, Gender
        FROM staff_new
        ORDER BY Sno ASC
    """)
    staff_data = cur.fetchall()
    cur.execute("SELECT COUNT(*) AS total FROM staff_new")
    total_staff = cur.fetchone()['total']
    cur.execute("SELECT COUNT(*) AS male FROM staff_new WHERE Gender = 'Male'")
    male_count = cur.fetchone()['male']
    cur.execute("SELECT COUNT(*) AS female FROM staff_new WHERE Gender = 'Female'")
    female_count = cur.fetchone()['female']

    cur.close()

    return render_template(
        "welcome.html",
        staff_data=staff_data,
        total_staff=total_staff,
        male_count=male_count,
        female_count=female_count
    )


@app.route('/dept_list')
def dept_list():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM dept_new WHERE Is_Delete = 0")
    data = cur.fetchall()
    cur.close()
    for d in data:
        d['Is_Active'] = 'Active' if d['Is_Active'] == 1 else 'Inactive'

    return render_template("dept_list.html", departments=data)

@app.route('/dept_add', methods=['GET', 'POST'])
def dept_add():
    if request.method == 'POST':
        dept_name = request.form['dept_name']
        description = request.form['description']
        status = request.form['status']

        Is_Active = 1 if status == "Active" else 0
        Is_Delete = 0  

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cur.execute("""
            SELECT * FROM dept_new 
            WHERE `Department Name`=%s AND Is_Delete=0
        """, (dept_name,))
        duplicate = cur.fetchone()

        if duplicate:
            flash("⚠️ Department name already exists!", "error")
            return redirect(url_for('dept_add'))
        cur.execute("""
            INSERT INTO dept_new (`Department Name`, `Description`, `Is_Active`, `Is_Delete`)
            VALUES (%s, %s, %s, %s)
        """, (dept_name, description, Is_Active, Is_Delete))

        mysql.connection.commit()
        cur.close()

        flash("Department Added Successfully!", "success")
        return redirect(url_for('dept_list'))

    return render_template("dept.html", dept=None, editing=False)

@app.route('/dept_delete/<int:id>')
def dept_delete(id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE dept_new SET Is_Delete = 1 WHERE id = %s", (id,))
    mysql.connection.commit()
    cur.close()

    flash("Department Deleted Successfully!", "danger")
    return redirect(url_for('dept_list'))
@app.route('/dept_edit/<int:id>', methods=['GET', 'POST'])
def dept_edit(id):

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM dept_new WHERE id=%s", (id,))
    dept = cur.fetchone()

    if request.method == 'POST':

        dept_name = request.form['dept_name']
        description = request.form['description']
        status = request.form['status']
        Is_Active = 1 if status == "Active" else 0
        cur.execute("""
            SELECT * FROM dept_new
            WHERE `Department Name`=%s AND id!=%s AND Is_Delete=0
        """, (dept_name, id))

        duplicate = cur.fetchone()

        if duplicate:
            flash("⚠️ Department name already exists!", "error")
            cur.close()
            return redirect(url_for('dept_edit', id=id))
        cur.execute("""
            UPDATE dept_new
            SET `Department Name`=%s, `Description`=%s, `Is_Active`=%s
            WHERE id=%s
        """, (dept_name, description, Is_Active, id))

        mysql.connection.commit()
        cur.close()

        flash("Department Updated!", "success")
        return redirect(url_for('dept_list'))

    cur.close()
    return render_template("dept.html", dept=dept, editing=True)
@app.route('/dept_status_change/<int:id>')
def dept_status_change(id):
    cur = mysql.connection.cursor()

    cur.execute("SELECT Is_Active FROM dept_new WHERE id=%s", (id,))
    row = cur.fetchone()
    if row:
        current_status = str(row[0]).strip()
        if current_status.lower() == "active":
            new_status = "Inactive"
        elif current_status.lower() == "inactive":
            new_status = "Active"
        elif current_status == "1":
            new_status = "0"
        elif current_status == "0":
            new_status = "1"

        cur.execute("UPDATE dept_new SET Is_Active=%s WHERE id=%s", (new_status, id))
        mysql.connection.commit()

    cur.close()
    return redirect(url_for('dept_list'))

@app.route('/staff_add', methods=['GET', 'POST'])
def staff_add():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT `Department Name` FROM dept_new WHERE Is_Delete = 0")
    departments = cur.fetchall()
    personal_enabled = session.get('official_saved', False)

    if request.method == 'POST':
        form_type = request.form.get("form_type")   
        if form_type == "official":
            name = request.form.get('name')
            emp_id = request.form.get('emp_id')
            Gender = request.form.get('Gender')
            dept_name = request.form.get('dept_name')
            doj = request.form.get('doj')
            designation = request.form.get('designation')
            image = request.files.get('image')

            cur.execute("SELECT * FROM staff_new WHERE EmpId=%s", (emp_id,))
            duplicate = cur.fetchone()
            if duplicate:
                flash(f"⚠️ Staff with Employee ID '{emp_id}' already exists!", "error")
                cur.close()
                return redirect(url_for('staff_add'))
            
            if not Gender:
                flash("⚠️ Please select Gender!", "error")
                return redirect(url_for('staff_add'))

            filename = None
            if image and image.filename:
                filename = secure_filename(image.filename)
                image.save(os.path.join('static/uploads', filename))

            cur.execute("""
                INSERT INTO staff_new (Name, EmpId, Gender,`Department Name`, doj, Designation, Image)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (name, emp_id, Gender, dept_name, doj, designation, filename))

            mysql.connection.commit()
            staff_id = cur.lastrowid
            cur.close()
            session['official_saved'] = True
            session['latest_staff_id'] = staff_id

            flash("Official Details Saved! Now fill Personal Details.", "success")
            return redirect(url_for('staff_add'))
        elif form_type == "personal":
            if not session.get('official_saved'):
                flash("⚠️ Please submit the Official Details first!", "error")
                return redirect(url_for('staff_add'))

            staff_id = session.get('latest_staff_id')
            dob = request.form.get('dob')
            marital_status = request.form.get('marital_status')
            address = request.form.get('address')
            mobile = request.form.get('mobile')
            email = request.form.get('email')

            if not address.strip():
                flash("⚠️ Address cannot be empty!", "error")
                return redirect(url_for('staff_add'))

            cur.execute("""
                UPDATE staff_new
                SET Dob=%s, `Marital Status`=%s, Address=%s, `Mobile Number`=%s, Email=%s
                WHERE Sno=%s
            """, (dob, marital_status, address, mobile, email, staff_id))

            mysql.connection.commit()
            cur.close()

            flash("Personal Details Saved Successfully!", "success")
            session['official_saved'] = False
            session['latest_staff_id'] = None

            return redirect(url_for('staff_list'))

    cur.close()
    return render_template(
        "staff_add.html",
        departments=departments,
        official_saved=session.get('official_saved', False),
        personal_enabled=session.get('official_saved', False) 
    )
@app.route('/check_emp_id', methods=['POST'])
def check_emp_id():
    emp_id = request.form.get('emp_id')
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM staff_new WHERE EmpId=%s", (emp_id,))
    duplicate = cur.fetchone()
    cur.close()
    if duplicate:
        return "exists"
    else:
        return "ok"
@app.route('/staff_list')
def staff_list():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("""
        SELECT 
            Sno,
            Name,
            EmpId,
            Gender,
            `Department Name`,
            doj,
            Designation,
            Image,
            `Marital Status`,
            Dob,
            `Mobile Number`,
            Email,
            Address
        FROM staff_new
        ORDER BY Sno ASC
    """)
    staff_data = cur.fetchall()
    cur.close()
    return render_template('staff_list.html', staff=staff_data)


@app.route('/check_email', methods=['POST'])
def check_email():
    email = request.form.get('email')
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM staff_new WHERE Email=%s", (email,))
    duplicate = cur.fetchone()
    cur.close()
    return "exists" if duplicate else "ok"
@app.route('/check_phone', methods=['POST'])
def check_phone():
    mobile = request.form.get('mobile') 

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM staff_new WHERE `Mobile Number`=%s", (mobile,))
    duplicate = cur.fetchone()
    cur.close()

    return "exists" if duplicate else "ok"

@app.route('/staff_edit/<int:sno>', methods=['GET', 'POST'])
def staff_edit(sno):
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM staff_new WHERE Sno=%s", (sno,))
    staff = cur.fetchone()
    cur.execute("SELECT `Department Name` FROM dept_new WHERE Is_Delete = 0")
    departments = cur.fetchall()

    if request.method == 'POST':
        form_type = request.form.get("form_type")
        continue_flag = request.form.get("continue_flag")
        if form_type == "official":
            name = request.form.get('name')
            emp_id = request.form.get('emp_id')
            Gender=request.form.get('Gender')
            dept_name = request.form.get('dept_name')
            doj = request.form.get('doj')
            designation = request.form.get('designation')
            image = request.files.get('image')
            filename = staff['Image']
            if image and image.filename:
                filename = secure_filename(image.filename)
                image.save(os.path.join('static/uploads', filename))

            cur.execute("""
                UPDATE staff_new
                SET Name=%s, EmpId=%s,Gender=%s, `Department Name`=%s,
                    doj=%s, Designation=%s, Image=%s
                WHERE Sno=%s
            """, (name, emp_id,Gender, dept_name, doj, designation, filename, sno))

            mysql.connection.commit()
            flash("Official details updated successfully!", "success")
            if continue_flag == "1":
                return redirect(url_for('staff_edit', sno=sno) + "?tab=personal")
            return redirect(url_for('staff_list'))
        elif form_type == "personal":
            dob = request.form.get('dob')
            marital_status = request.form.get('marital_status')
            address = request.form.get('address')
            mobile = request.form.get('mobile')
            email = request.form.get('email')

            cur.execute("""
                UPDATE staff_new
                SET Dob=%s, `Marital Status`=%s, Address=%s,
                    `Mobile Number`=%s, Email=%s
                WHERE Sno=%s
            """, (dob, marital_status, address, mobile, email, sno))

            mysql.connection.commit()
            flash("Personal details updated successfully!", "success")

            return redirect(url_for('staff_list'))

    cur.close()

    return render_template(
        "staff_add.html",
        staff=staff,
        departments=departments,
        personal_saved=True
    )
@app.route('/staff_delete/<int:sno>')
def staff_delete(sno):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM staff_new WHERE Sno=%s", (sno,))
    mysql.connection.commit()
    cur.close()
    flash("Staff deleted successfully!", "danger")
    return redirect(url_for('staff_list'))
if __name__ == '__main__':
    app.run(debug=True)
