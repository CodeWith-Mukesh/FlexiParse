from flask import Flask,request,jsonify,render_template
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import os
load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
os.makedirs('uploads',exist_ok =True)

vectorstore = None

@app.route('/health')
def health():
    return jsonify({'status':'ok','service':'FlexiParse'}), 200

@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(_error):
    return jsonify({'error': 'PDF exceeds the 50 MB upload limit.'}), 413

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=["POST"])
def upload_pdf():
    global vectorstore
    file = request.files.get('pdf')
    if file is None or file.filename == '':
        return jsonify({'error':'No file selected'}),400
    filename = secure_filename(file.filename)
    if not filename.lower().endswith('.pdf'):
        return jsonify({'error':'Please upload a PDF file.'}),400

    try:
        path = os.path.join(app.config['UPLOAD_FOLDER'],filename)
        from db import vectorstore as build_vectorstore
        file.save(path)
        vectorstore = build_vectorstore(path)
        return jsonify({'message':'PDF uploaded and processed successfully'})
    except Exception as e:
        app.logger.exception("PDF upload failed")
        return jsonify({'error':str(e)}),500

@app.route('/query',methods=['POST'])
def query():
    global vectorstore
    if vectorstore is None:
        return jsonify({'error':'No PDF uploaded'}),400
    data = request.get_json()
    question = data.get('question','')

    try:
        from chain import get_prompt
        chain = get_prompt(vectorstore)
        result = chain.invoke({'query':question})
        return jsonify({'answer':result.get('result', '')})
    except Exception as e:
        error_str = str(e)
        if "RESOURCE_EXHAUSTED" in error_str and "429" in error_str:
            error_msg = "Gemini API free tier quota exceeded. Please upgrade your Google Cloud billing plan at https://console.cloud.google.com/billing or wait for quota reset."
        else:
            error_msg = error_str
        return jsonify({'error': error_msg}), 500

@app.route('/ask', methods=['POST'])
def ask():
    return query()

@app.route('/about')
def about():
    return render_template('about.html')


if __name__ =='__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '7860')))