from flask import Flask, render_template, request, jsonify
from transpiler.cpp_to_python import CppToPython
from transpiler.python_to_cpp import PythonToCpp

app = Flask(__name__)

cpp_to_py = CppToPython()
py_to_cpp = PythonToCpp()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/translate', methods=['POST'])
def translate():
    data = request.get_json()
    code = data.get('code', '')
    direction = data.get('direction', 'cpp_to_py')

    try:
        if direction == 'cpp_to_py':
            result = cpp_to_py.translate(code)
            source_lang = 'C++'
            target_lang = 'Python'
        else:
            result = py_to_cpp.translate(code)
            source_lang = 'Python'
            target_lang = 'C++'

        return jsonify({
            'success': True,
            'result': result,
            'source_lang': source_lang,
            'target_lang': target_lang
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


def run_server(host='0.0.0.0', port=5050, debug=False):
    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    run_server(debug=True)
