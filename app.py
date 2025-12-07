"""
APLIKASI WEB STRATIFIED RANDOMIZATION
"""

from flask import Flask, render_template, request, jsonify, send_file, session
import pandas as pd
import random
import datetime
import os
import json
from werkzeug.utils import secure_filename
import io
import traceback
import string  # added
import csv  # add near other imports
import uuid
import shutil

app = Flask(__name__)
app.secret_key = 'stratified_randomization_secret_key_2024'

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'csv'}

BASE_UPLOAD_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'private_uploads'))
os.makedirs(BASE_UPLOAD_ROOT, exist_ok=True)

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_kategori_usia(tanggal_lahir_str):
    today = datetime.date.today()
    try:
        dob = datetime.datetime.strptime(str(tanggal_lahir_str), '%d-%m-%Y').date()
    except ValueError:
        try:
            dob = datetime.datetime.strptime(str(tanggal_lahir_str), '%Y-%m-%d').date()
        except ValueError:
            try:
                dob = datetime.datetime.strptime(str(tanggal_lahir_str).split(' ')[0], '%Y-%m-%d').date()
            except ValueError:
                return "error"
    
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    
    if age < 16:
        return '< 16 tahun'
    elif 16 <= age <= 19:
        return '16-19 tahun'
    else:
        return '> 19 tahun'


def get_kategori_tinggi(tinggi_cm):
    try:
        tinggi = float(tinggi_cm)
        if tinggi < 160:
            return '< 160 cm'
        elif 160 <= tinggi <= 170:
            return '160-170 cm'
        else:
            return '> 170 cm'
    except (ValueError, TypeError):
        return 'unknown'


def get_kategori_berat(berat_kg):
    try:
        berat = float(berat_kg)
        if berat < 50:
            return '< 50 kg'
        elif 50 <= berat <= 70:
            return '50-70 kg'
        else:
            return '> 70 kg'
    except (ValueError, TypeError):
        return 'unknown'


def get_kategori_kesehatan(masalah_kesehatan):
    masalah_lower = str(masalah_kesehatan).lower().strip()
    if 'tidak' in masalah_lower or masalah_lower == 'no' or masalah_lower == '0':
        return 'tidak ada'
    else:
        return 'ada'


def baca_file_data(file_path):
    data_peserta = []
    
    try:
        file_extension = os.path.splitext(file_path)[1].lower()
        print(f"Reading file with extension: {file_extension}")
        
        if file_extension == '.xlsx':
            df = pd.read_excel(file_path)
        elif file_extension == '.csv':
            # Try different encodings and separators for CSV
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except:
                try:
                    df = pd.read_csv(file_path, encoding='latin-1')
                except:
                    try:
                        df = pd.read_csv(file_path, encoding='utf-8', sep=';')
                    except:
                        df = pd.read_csv(file_path, encoding='latin-1', sep=';')
        else:
            return (False, f"Format file '{file_extension}' tidak didukung.")
        
        print(f"File loaded. Shape: {df.shape}")
        print(f"Columns found: {list(df.columns)}")
        
        # Clean column names
        df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')
        print(f"Cleaned columns: {list(df.columns)}")
        
        required_columns = ['inisial', 'tanggal_lahir', 'jenis_kelamin', 
                            'tinggi_badan', 'berat_badan', 'status', 'masalah_kesehatan']
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return (False, f"Kolom berikut tidak ditemukan: {', '.join(missing_columns)}. Kolom yang ada: {', '.join(df.columns)}")
        
        for index, row in df.iterrows():
            peserta = {
                'inisial': str(row['inisial']).upper().strip(),
                'tanggal_lahir': str(row['tanggal_lahir']).strip(),
                'jenis_kelamin': str(row['jenis_kelamin']).lower().strip(),
                'tinggi_badan': float(row['tinggi_badan']),
                'berat_badan': float(row['berat_badan']),
                'status': str(row['status']).strip(),
                'masalah_kesehatan': str(row['masalah_kesehatan']).lower().strip()
            }
            data_peserta.append(peserta)
        
        print(f"Successfully parsed {len(data_peserta)} records")
        return (True, data_peserta)
        
    except Exception as e:
        print(f"Error reading file: {str(e)}")
        traceback.print_exc()
        return (False, f"Error membaca file: {str(e)}")


def stratified_randomization(data_peserta):
    strata_groups = {}
    strata_info = []
    
    for peserta in data_peserta:
        kategori_usia = get_kategori_usia(peserta['tanggal_lahir'])
        kategori_gender = peserta['jenis_kelamin']
        kategori_tinggi = get_kategori_tinggi(peserta['tinggi_badan'])
        kategori_berat = get_kategori_berat(peserta['berat_badan'])
        kategori_kesehatan = get_kategori_kesehatan(peserta['masalah_kesehatan'])
        
        stratum_key = (kategori_usia, kategori_gender, kategori_tinggi, 
                       kategori_berat, kategori_kesehatan)
        
        strata_groups.setdefault(stratum_key, []).append(peserta)
    
    for stratum, group in strata_groups.items():
        strata_info.append({
            'stratum': ' | '.join(stratum),
            'count': len(group)
        })
    
    kelompok_A = []
    kelompok_B = []
    
    for stratum_key, peserta_list in strata_groups.items():
        random.shuffle(peserta_list)
        mid_point = len(peserta_list) // 2
        kelompok_A.extend(peserta_list[:mid_point])
        kelompok_B.extend(peserta_list[mid_point:])
    
    return {
        'strata_info': strata_info,
        'kelompok_A': kelompok_A,
        'kelompok_B': kelompok_B
    }


def proses_berdasarkan_status(data_peserta):
    data_by_status = {
        'Siswa SMA': [],
        'Mahasiswa': []
    }
    
    for peserta in data_peserta:
        status = peserta['status']
        if 'sma' in status.lower():
            data_by_status['Siswa SMA'].append(peserta)
        elif 'mahasiswa' in status.lower():
            data_by_status['Mahasiswa'].append(peserta)
    
    hasil = {}
    for status, peserta_list in data_by_status.items():
        if peserta_list:
            result = stratified_randomization(peserta_list)
            hasil[status] = {
                'kelompok_A': result['kelompok_A'],
                'kelompok_B': result['kelompok_B'],
                'strata_info': result['strata_info'],
                'total': len(peserta_list)
            }
        else:
            hasil[status] = {
                'kelompok_A': [],
                'kelompok_B': [],
                'strata_info': [],
                'total': 0
            }
    
    return hasil


def get_statistics(data_peserta):
    stats = {
        'total': len(data_peserta),
        'status': {'Siswa SMA': 0, 'Mahasiswa': 0},
        'jenis_kelamin': {'laki-laki': 0, 'perempuan': 0},
        'masalah_kesehatan': {'ada': 0, 'tidak ada': 0},
        'tinggi_badan': {'min': 0, 'max': 0, 'avg': 0},
        'berat_badan': {'min': 0, 'max': 0, 'avg': 0}
    }
    
    if not data_peserta:
        return stats
    
    tinggi_list = []
    berat_list = []
    
    for p in data_peserta:
        if 'sma' in p['status'].lower():
            stats['status']['Siswa SMA'] += 1
        else:
            stats['status']['Mahasiswa'] += 1
        
        if p['jenis_kelamin'] == 'laki-laki':
            stats['jenis_kelamin']['laki-laki'] += 1
        else:
            stats['jenis_kelamin']['perempuan'] += 1
        
        if 'tidak' in p['masalah_kesehatan']:
            stats['masalah_kesehatan']['tidak ada'] += 1
        else:
            stats['masalah_kesehatan']['ada'] += 1
        
        tinggi_list.append(p['tinggi_badan'])
        berat_list.append(p['berat_badan'])
    
    stats['tinggi_badan'] = {
        'min': min(tinggi_list),
        'max': max(tinggi_list),
        'avg': round(sum(tinggi_list) / len(tinggi_list), 1)
    }
    stats['berat_badan'] = {
        'min': min(berat_list),
        'max': max(berat_list),
        'avg': round(sum(berat_list) / len(berat_list), 1)
    }
    
    return stats


def save_to_history(original_name, saved_name, count):
    history_file = os.path.join(UPLOAD_FOLDER, 'history.json')
    
    history = []
    if os.path.exists(history_file):
        with open(history_file, 'r') as f:
            history = json.load(f)
    
    history.insert(0, {
        'original_name': original_name,
        'saved_name': saved_name,
        'count': count,
        'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    
    history = history[:20]
    
    with open(history_file, 'w') as f:
        json.dump(history, f)


def delete_from_history(saved_name):
    history_file = os.path.join(UPLOAD_FOLDER, 'history.json')
    
    if os.path.exists(history_file):
        with open(history_file, 'r') as f:
            history = json.load(f)
        
        history = [h for h in history if h['saved_name'] != saved_name]
        
        with open(history_file, 'w') as f:
            json.dump(history, f)
    
    # Delete the actual file
    file_path = os.path.join(UPLOAD_FOLDER, saved_name)
    if os.path.exists(file_path):
        os.remove(file_path)


def clear_history():
    history_file = os.path.join(UPLOAD_FOLDER, 'history.json')
    # delete uploaded files referenced in history
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r') as f:
                hist = json.load(f)
            for h in hist:
                fp = os.path.join(UPLOAD_FOLDER, h.get('saved_name', ''))
                if fp.startswith(UPLOAD_FOLDER) and os.path.exists(fp):
                    try:
                        os.remove(fp)
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            os.remove(history_file)
        except Exception:
            pass

def get_session_upload_dir():
    sid = session.get('sid')
    if not sid:
        sid = uuid.uuid4().hex
        session['sid'] = sid
        session.modified = True
    path = os.path.join(BASE_UPLOAD_ROOT, sid)
    os.makedirs(path, exist_ok=True)
    return path

@app.route('/history/reprocess/<saved_name>', methods=['GET'])
def reprocess_history_session(saved_name):
    """
    Reprocess a previously uploaded file from this session's private dir.
    saved_name is the basename stored in session history.
    """
    upload_dir = get_session_upload_dir()
    file_path = os.path.join(upload_dir, saved_name)
    if not os.path.exists(file_path):
        return jsonify({'success': False, 'error': 'File not found'})
    ok, data_peserta = baca_file_data(file_path)
    if not ok:
        return jsonify({'success': False, 'error': data_peserta})
    statistics = get_statistics(data_peserta)
    hasil_alokasi = proses_berdasarkan_status(data_peserta)

    # update session pointers so Download works for this file
    session['last_saved'] = file_path
    session['last_original'] = request.args.get('original', saved_name)
    session.modified = True

    return jsonify({
        'success': True,
        'filename': session['last_original'],
        'statistics': statistics,
        'hasil_alokasi': hasil_alokasi
    })


@app.route('/', methods=['GET'])
def index():
    # Clear per-session history on page load so reload doesn't show previous file
    session.pop('last_original', None)
    session.pop('last_saved', None)
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    print("\n" + "="*50)
    print("UPLOAD REQUEST RECEIVED")
    print("="*50)
    
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file uploaded'})
        
        file = request.files['file']
        print(f"Filename: {file.filename}")
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'})
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            unique_filename = f"{timestamp}_{filename}"
            # Save to a per-session private directory with a random name
            upload_dir = get_session_upload_dir()
            ext = os.path.splitext(file.filename)[1].lower()
            saved_name = uuid.uuid4().hex + ext
            saved_path = os.path.join(upload_dir, saved_name)
            
            print(f"Saving file to: {saved_path}")
            file.save(saved_path)
            print(f"File saved. Size: {os.path.getsize(saved_path)} bytes")
            
            success, result = baca_file_data(saved_path)
            
            if not success:
                print(f"ERROR: {result}")
                return jsonify({'success': False, 'error': result})
            
            data_peserta = result
            statistics = get_statistics(data_peserta)
            hasil_alokasi = proses_berdasarkan_status(data_peserta)
            
            session['last_saved'] = saved_path  # full private path
            session['last_original'] = file.filename
            session.modified = True
            
            # Track only in session (no global history exposed)
            
            return jsonify({
                'success': True,
                'filename': file.filename,
                'statistics': statistics,
                'hasil_alokasi': hasil_alokasi
            })
        
        return jsonify({'success': False, 'error': 'Unsupported file format. Use .xlsx or .csv'})
    
    except Exception as e:
        print(f"EXCEPTION: {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'})

@app.route('/download', methods=['GET'])
def download_result():
    # Only allow if session has a file
    saved_path = session.get('last_saved')
    original_name = session.get('last_original', 'results')
    if not saved_path or not os.path.exists(saved_path):
        return jsonify({'success': False, 'error': 'No results available to download'})

    ok, data_peserta = baca_file_data(saved_path)
    if not ok:
        return jsonify({'success': False, 'error': data_peserta})

    hasil_alokasi = proses_berdasarkan_status(data_peserta)
    base_name = os.path.splitext(original_name)[0]
    fmt = request.args.get('format', 'xlsx').lower()

    if fmt == 'csv':
        import csv, io
        out_txt = io.StringIO()
        writer = csv.writer(out_txt)
        writer.writerow(['Initials','Date of Birth','Gender','Height (cm)','Weight (kg)','Status','Health Issues','Group'])
        for status, data in hasil_alokasi.items():
            for p in data['kelompok_A']:
                writer.writerow([p['inisial'], p['tanggal_lahir'], p['jenis_kelamin'], p['tinggi_badan'], p['berat_badan'], p['status'], p['masalah_kesehatan'], 'A'])
            for p in data['kelompok_B']:
                writer.writerow([p['inisial'], p['tanggal_lahir'], p['jenis_kelamin'], p['tinggi_badan'], p['berat_badan'], p['status'], p['masalah_kesehatan'], 'B'])
        mem = io.BytesIO(out_txt.getvalue().encode('utf-8')); mem.seek(0)
        resp = send_file(mem, mimetype='text/csv', as_attachment=True, download_name=f'{base_name}_result.csv')
    else:
        import io
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            for status, data in hasil_alokasi.items():
                rows = []
                for p in data['kelompok_A']:
                    row = p.copy(); row['Group'] = 'A'; rows.append(row)
                for p in data['kelompok_B']:
                    row = p.copy(); row['Group'] = 'B'; rows.append(row)
                if rows:
                    df = pd.DataFrame(rows)
                    df.columns = ['Initials','Date of Birth','Gender','Height (cm)','Weight (kg)','Status','Health Issues','Group']
                    df.to_excel(writer, sheet_name=status, index=False)
        output.seek(0)
        resp = send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name=f'{base_name}_result.xlsx')

    resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp.headers['Pragma'] = 'no-cache'
    resp.headers['Expires'] = '0'
    return resp


@app.route('/download-template', methods=['GET'])
def download_template():
    fmt = request.args.get('format', 'xlsx').lower()
    columns = ['inisial','tanggal_lahir','jenis_kelamin','tinggi_badan','berat_badan','status','masalah_kesehatan']

    if fmt == 'csv':
        import csv
        out_txt = io.StringIO()
        writer = csv.writer(out_txt)
        writer.writerow(columns)
        # optional example row
        writer.writerow(['AAA','2006-06-17','laki-laki','170','60','Siswa SMA','tidak ada'])
        mem = io.BytesIO(out_txt.getvalue().encode('utf-8'))
        mem.seek(0)
        return send_file(mem, mimetype='text/csv', as_attachment=True, download_name='template_dataset.csv')

    # xlsx
    df = pd.DataFrame(columns=columns)
    # optional example rows
    df.loc[0] = ['AAA','2006-06-17','laki-laki',170,60,'Siswa SMA','tidak ada']
    df.loc[1] = ['BBB','2002-03-11','perempuan',162,54,'Mahasiswa','ada']
    mem = io.BytesIO()
    with pd.ExcelWriter(mem, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Template')
    mem.seek(0)
    return send_file(mem,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                     as_attachment=True,
                     download_name='template_dataset.xlsx')


def generate_dummy_dataset(n=500):
    # Produce >= n entries, alpha-only initials
    statuses = ['Siswa SMA', 'Mahasiswa']
    genders = ['laki-laki', 'perempuan']
    healths = ['tidak ada', 'ada']
    data = []
    start_date = datetime.date(1999, 1, 1)
    end_date = datetime.date(2010, 12, 31)
    delta_days = (end_date - start_date).days

    def rand_initials():
        return ''.join(random.choice(string.ascii_uppercase) for _ in range(3))

    for i in range(n):
        dob = start_date + datetime.timedelta(days=random.randint(0, delta_days))
        jk = random.choice(genders)
        status = random.choices(statuses, weights=[0.55, 0.45], k=1)[0]
        tinggi = round(random.uniform(150, 185), 1)
        berat = round(random.uniform(45, 85), 1)
        kesehatan = random.choices(healths, weights=[0.8, 0.2], k=1)[0]
        data.append({
            'inisial': rand_initials(),
            'tanggal_lahir': dob.strftime('%Y-%m-%d'),
            'jenis_kelamin': jk,
            'tinggi_badan': tinggi,
            'berat_badan': berat,
            'status': status,
            'masalah_kesehatan': kesehatan
        })
    return data


@app.route('/dummy', methods=['GET'])
def dummy():
    """
    Generate a dummy CSV (≈520 rows) and let the user download it.
    Does NOT auto-process, set session, or write history.
    """
    try:
        data_peserta = generate_dummy_dataset(520)

        # Build CSV in memory
        columns = ['inisial','tanggal_lahir','jenis_kelamin','tinggi_badan','berat_badan','status','masalah_kesehatan']
        out_txt = io.StringIO()
        writer = csv.writer(out_txt)
        writer.writerow(columns)
        for p in data_peserta:
            writer.writerow([
                p['inisial'],
                p['tanggal_lahir'],
                p['jenis_kelamin'],
                p['tinggi_badan'],
                p['berat_badan'],
                p['status'],
                p['masalah_kesehatan']
            ])
        mem = io.BytesIO(out_txt.getvalue().encode('utf-8'))
        mem.seek(0)

        resp = send_file(
            mem,
            mimetype='text/csv',
            as_attachment=True,
            download_name='dummy_dataset.csv'
        )
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        resp.headers['Pragma'] = 'no-cache'
        resp.headers['Expires'] = '0'
        return resp
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/download-dummy/<saved_name>', methods=['GET'])
def download_dummy_file(saved_name):
    file_path = os.path.join(UPLOAD_FOLDER, saved_name)
    if not os.path.exists(file_path):
        return jsonify({'success': False, 'error': 'File not found'}), 404

    # Find original name for nicer download name
    download_name = 'dummy_dataset.csv'
    history_file = os.path.join(UPLOAD_FOLDER, 'history.json')
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r') as f:
                hist = json.load(f)
            for h in hist:
                if h.get('saved_name') == saved_name:
                    download_name = h.get('original_name', download_name)
                    break
        except Exception:
            pass

    resp = send_file(
        file_path,
        mimetype='text/csv',
        as_attachment=True,
        download_name=download_name
    )
    resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    resp.headers['Pragma'] = 'no-cache'
    resp.headers['Expires'] = '0'
    return resp


@app.route('/history', methods=['GET'])
def history():
    """
    Returns upload history for the sidebar.
    """
    item = session.get('last_original')
    if not item:
        return jsonify({'success': True, 'history': []})
    return jsonify({'success': True, 'history': [{
        'original_name': item,
        'saved_name': os.path.basename(session.get('last_saved', '')),
        'count': None,
        'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    }]})

@app.route('/history/delete/<saved_name>', methods=['DELETE'])
def delete_history(saved_name):
    delete_from_history(saved_name)
    return jsonify({'success': True})

@app.route('/history/reprocess/<saved_name>', methods=['GET'])
def reprocess_history(saved_name):
    file_path = os.path.join(UPLOAD_FOLDER, saved_name)
    if not os.path.exists(file_path):
        return jsonify({'success': False, 'error': 'File not found'})
    # find original name for display
    history_file = os.path.join(UPLOAD_FOLDER, 'history.json')
    original_name = saved_name
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r') as f:
                hist = json.load(f)
            for h in hist:
                if h.get('saved_name') == saved_name:
                    original_name = h.get('original_name', saved_name)
                    break
        except Exception:
            pass
    success, result = baca_file_data(file_path)
    if not success:
        return jsonify({'success': False, 'error': result})
    data_peserta = result
    statistics = get_statistics(data_peserta)
    hasil_alokasi = proses_berdasarkan_status(data_peserta)
    session['last_saved'] = saved_name
    session['last_original'] = original_name
    session.modified = True
    return jsonify({
        'success': True,
        'filename': original_name,
        'statistics': statistics,
        'hasil_alokasi': hasil_alokasi
    })


@app.route('/history/clear', methods=['DELETE'])
def clear_history_route():
    clear_history()
    return jsonify({'success': True})


if __name__ == '__main__':
    # Run Flask app in development mode
    app.run(host='127.0.0.1', port=5000, debug=True)