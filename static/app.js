let direction = 'cpp_to_py';

document.getElementById('btn-cpp-to-py').addEventListener('click', function () {
    direction = 'cpp_to_py';
    document.getElementById('btn-cpp-to-py').classList.add('active');
    document.getElementById('btn-py-to-cpp').classList.remove('active');
    document.getElementById('source-label').textContent = 'C++ Code';
    document.getElementById('target-label').textContent = 'Python Code';
    document.getElementById('source-code').placeholder = 'Paste your C++ code here...';
    document.getElementById('target-code').placeholder = 'Output will appear here...';
    clearResult();
});

document.getElementById('btn-py-to-cpp').addEventListener('click', function () {
    direction = 'py_to_cpp';
    document.getElementById('btn-py-to-cpp').classList.add('active');
    document.getElementById('btn-cpp-to-py').classList.remove('active');
    document.getElementById('source-label').textContent = 'Python Code';
    document.getElementById('target-label').textContent = 'C++ Code';
    document.getElementById('source-code').placeholder = 'Paste your Python code here...';
    document.getElementById('target-code').placeholder = 'Output will appear here...';
    clearResult();
});

function translateCode() {
    const code = document.getElementById('source-code').value;
    const btn = document.getElementById('btn-translate');
    const errorDiv = document.getElementById('error-message');

    if (!code.trim()) {
        showError('Please enter some code to translate.');
        return;
    }

    btn.disabled = true;
    btn.textContent = 'Translating...';
    errorDiv.classList.add('hidden');

    fetch('/translate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: code, direction: direction })
    })
    .then(res => res.json())
    .then(data => {
        btn.disabled = false;
        btn.textContent = 'Translate ▶';
        if (data.success) {
            document.getElementById('target-code').value = data.result;
        } else {
            showError(data.error || 'Translation failed.');
        }
    })
    .catch(err => {
        btn.disabled = false;
        btn.textContent = 'Translate ▶';
        showError('Network error: ' + err.message);
    });
}

function clearSource() {
    document.getElementById('source-code').value = '';
    clearResult();
}

function clearResult() {
    document.getElementById('target-code').value = '';
}

function copyResult() {
    const target = document.getElementById('target-code');
    target.select();
    document.execCommand('copy');
    const btn = document.querySelector('.btn-copy');
    btn.textContent = 'Copied!';
    setTimeout(() => { btn.textContent = 'Copy'; }, 1500);
}

function showError(msg) {
    const errorDiv = document.getElementById('error-message');
    errorDiv.textContent = msg;
    errorDiv.classList.remove('hidden');
}

const examples = {
    cpp_hello: {
        direction: 'cpp_to_py',
        code: `#include <iostream>
using namespace std;

int main() {
    cout << "Hello, World!" << endl;
    return 0;
}`
    },
    cpp_loop: {
        direction: 'cpp_to_py',
        code: `#include <iostream>
using namespace std;

int main() {
    for (int i = 0; i < 10; i++) {
        cout << i << " ";
    }
    return 0;
}`
    },
    cpp_class: {
        direction: 'cpp_to_py',
        code: `#include <iostream>
using namespace std;

class Animal {
public:
    string name;
    void speak() {
        cout << name << " makes a sound" << endl;
    }
};

int main() {
    Animal dog;
    dog.name = "Dog";
    dog.speak();
    return 0;
}`
    },
    py_hello: {
        direction: 'py_to_cpp',
        code: `print("Hello, World!")`
    },
    py_loop: {
        direction: 'py_to_cpp',
        code: `def main():
    for i in range(10):
        print(i, end=" ")

if __name__ == "__main__":
    main()`
    },
    py_class: {
        direction: 'py_to_cpp',
        code: `class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        print(f"{self.name} makes a sound")

dog = Animal("Dog")
dog.speak()`
    }
};

function loadExample(name) {
    const ex = examples[name];
    if (!ex) return;

    if (ex.direction === 'cpp_to_py') {
        document.getElementById('btn-cpp-to-py').classList.add('active');
        document.getElementById('btn-py-to-cpp').classList.remove('active');
        direction = 'cpp_to_py';
        document.getElementById('source-label').textContent = 'C++ Code';
        document.getElementById('target-label').textContent = 'Python Code';
    } else {
        document.getElementById('btn-py-to-cpp').classList.add('active');
        document.getElementById('btn-cpp-to-py').classList.remove('active');
        direction = 'py_to_cpp';
        document.getElementById('source-label').textContent = 'Python Code';
        document.getElementById('target-label').textContent = 'C++ Code';
    }

    document.getElementById('source-code').value = ex.code;
    clearResult();
}
