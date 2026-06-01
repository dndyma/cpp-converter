import re

class PythonToCpp:
    def __init__(self):
        self.indent_level = 0
        self.indent_size = 4
        self.pending_close = 0
        self.inside_class_name = None
        self.seen_main_def = False
        self.skip_until_indent = -1

    def translate(self, py_code):
        self.__init__()
        lines = py_code.split('\n')
        result = ['#include <iostream>', '#include <string>',
                  '', 'using namespace std;', '']

        header_end = len(result)

        for raw_line in lines:
            stripped = raw_line.strip()

            if not stripped:
                if self.skip_until_indent >= 0:
                    continue
                result.append('')
                continue

            indent = self._detect_indent(raw_line)

            if self.skip_until_indent >= 0:
                if indent > self.skip_until_indent:
                    continue
                else:
                    self.skip_until_indent = -1
                    continue

            while indent < self.indent_level and self.pending_close > 0:
                self.indent_level -= 1
                self.pending_close -= 1
                result.append('    ' * self.indent_level + '}')

            self.indent_level = indent

            outputs = self._translate_line(stripped)
            if outputs:
                result.extend(outputs)

        while self.pending_close > 0:
            self.indent_level -= 1
            self.pending_close -= 1
            result.append('    ' * max(0, self.indent_level) + '}')

        if not self.seen_main_def:
            has_func_or_class = False
            for raw in lines:
                s = raw.strip()
                if s.startswith('def ') or s.startswith('class '):
                    has_func_or_class = True
                    break
            if not has_func_or_class:
                body = result[header_end:]
                non_empty = [l for l in body if l.strip()]
                if non_empty:
                    body_lines = []
                    for line in body:
                        if line.strip():
                            body_lines.append('    ' + line)
                        else:
                            body_lines.append('')
                    result = result[:header_end] + ['int main() {'] + body_lines + ['    return 0;', '}']

        return '\n'.join(result)

    def _detect_indent(self, raw_line):
        spaces = len(raw_line) - len(raw_line.lstrip())
        return spaces // self.indent_size

    def _indent(self):
        return '    ' * self.indent_level

    def _translate_line(self, line):
        indent = self._indent()

        if line.startswith('#'):
            return [indent + '//' + line[1:]]

        if line.startswith('import '):
            m = re.match(r'import\s+(\w+)', line)
            if m and m.group(1) == 'math':
                return ['#include <cmath>']
            return []

        if 'print(' in line:
            return self._xlate_print(line)

        if 'input(' in line:
            return self._xlate_input(line)

        out = self._xlate_main(line)
        if out is not None:
            return out

        out = self._xlate_if(line)
        if out is not None:
            return out

        out = self._xlate_elif(line)
        if out is not None:
            return out

        out = self._xlate_else(line)
        if out is not None:
            return out

        out = self._xlate_for(line)
        if out is not None:
            return out

        out = self._xlate_while(line)
        if out is not None:
            return out

        out = self._xlate_def(line)
        if out is not None:
            return out

        out = self._xlate_class(line)
        if out is not None:
            return out

        out = self._xlate_return(line)
        if out is not None:
            return out

        out = self._xlate_assignment(line)
        if out is not None:
            return out

        out = self._xlate_expression(line)
        if out is not None:
            return out

        return [indent + line + ';']

    def _xlate_print(self, line):
        indent = self._indent()
        m = re.match(r'print\s*\((.*)\)\s*$', line)

        if not m:
            return [indent + line + ';']

        args = m.group(1).strip()

        end_match = re.search(r',\s*end\s*=\s*["\'](.*?)["\']', args)
        end_val = ''
        if end_match:
            end_val = end_match.group(1)
            args = re.sub(r',\s*end\s*=\s*["\'].*?["\']', '', args).strip()

        if not args:
            return [indent + 'cout << endl;']

        split_args = self._split_args(args)

        if end_val == '':
            if split_args:
                expr = ' << '.join(split_args)
                return [indent + f'cout << {expr} << endl;']
            return [indent + f'cout << {args} << endl;']

        if end_val == ' ':
            if split_args:
                expr = ' << '.join(split_args)
                return [indent + f'cout << {expr} << " ";']
            return [indent + f'cout << {args} << " ";']

        if split_args:
            expr = ' << '.join(split_args)
            return [indent + f'cout << {expr} << "{end_val}";']
        return [indent + f'cout << {args} << "{end_val}";']

    def _xlate_input(self, line):
        indent = self._indent()
        m = re.match(r'(\w+)\s*=\s*input\s*\((.*)\)\s*$', line)
        if m:
            var = m.group(1)
            prompt = m.group(2).strip()
            results = []
            if prompt and prompt not in ('', '""', "''"):
                clean = prompt.strip('"').strip("'")
                results.append(indent + f'cout << "{clean}";')
            results.append(indent + f'string {var};')
            results.append(indent + f'getline(cin, {var});')
            return results
        return None

    def _xlate_if(self, line):
        m = re.match(r'if\s+(.+?)\s*:\s*$', line)
        if m:
            cond = self._xlate_cond(m.group(1))
            self.pending_close += 1
            self.indent_level += 1
            return [self._indent_prev() + f'if ({cond}) {{']
        return None

    def _xlate_elif(self, line):
        m = re.match(r'elif\s+(.+?)\s*:\s*$', line)
        if m:
            cond = self._xlate_cond(m.group(1))
            prev = self._indent()
            self.indent_level += 1
            self.pending_close += 1
            return [prev + f'else if ({cond}) {{']
        return None

    def _xlate_else(self, line):
        if re.match(r'else\s*:\s*$', line):
            prev = self._indent()
            self.indent_level += 1
            self.pending_close += 1
            return [prev + 'else {']
        return None

    def _xlate_for(self, line):
        m = re.match(r'for\s+(\w+)\s+in\s+range\s*\(\s*(\w+)\s*\)\s*:\s*$', line)
        if m:
            var = m.group(1)
            limit = m.group(2)
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + f'for (int {var} = 0; {var} < {limit}; ++{var}) {{']

        m = re.match(r'for\s+(\w+)\s+in\s+range\s*\(\s*(\d+)\s*,\s*(\w+)\s*\)\s*:\s*$', line)
        if m:
            var = m.group(1)
            start = m.group(2)
            end = m.group(3)
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + f'for (int {var} = {start}; {var} < {end}; ++{var}) {{']

        m = re.match(r'for\s+(\w+)\s+in\s+range\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*:\s*$', line)
        if m:
            var = m.group(1)
            start = m.group(2)
            end = m.group(3)
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + f'for (int {var} = {start}; {var} < {end}; ++{var}) {{']

        m = re.match(r'for\s+(\w+)\s+in\s+(\w+)\s*:\s*$', line)
        if m:
            var = m.group(1)
            container = m.group(2)
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + f'for (auto& {var} : {container}) {{']
        return None

    def _xlate_while(self, line):
        m = re.match(r'while\s+(.+?)\s*:\s*$', line)
        if m:
            cond = self._xlate_cond(m.group(1))
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + f'while ({cond}) {{']
        return None

    def _xlate_def(self, line):
        m = re.match(r'def\s+(\w+)\s*\((.*)\)\s*:\s*$', line)
        if m:
            name = m.group(1)
            params_str = m.group(2).strip()
            cpp_params = self._xlate_py_params(params_str)

            if name == 'main':
                self.seen_main_def = True
                self.indent_level += 1
                self.pending_close += 1
                return [self._indent_prev() + 'int main() {']

            if self.inside_class_name and name == '__init__':
                cpp_name = self.inside_class_name
                self.indent_level += 1
                self.pending_close += 1
                return [self._indent_prev() + f'{cpp_name}({cpp_params}) {{']

            ret = self._infer_return(name)
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + f'{ret} {name}({cpp_params}) {{']
        return None

    def _xlate_class(self, line):
        m = re.match(r'class\s+(\w+)(?:\(.*?\))?\s*:\s*$', line)
        if m:
            self.inside_class_name = m.group(1)
            results = [self._indent() + f'class {self.inside_class_name} {{',
                       self._indent() + 'public:']
            self.indent_level += 1
            return results
        return None

    def _xlate_return(self, line):
        m = re.match(r'return\s+(.+)\s*$', line)
        if m:
            val = m.group(1).replace('True', 'true').replace('False', 'false').replace('None', 'nullptr')
            return [self._indent() + f'return {val};']
        if line.strip() == 'return':
            return [self._indent() + 'return;']
        return None

    def _xlate_assignment(self, line):
        m = re.match(r'(\w+)\s*=\s*(.+)$', line)
        if m:
            var = m.group(1)
            val = m.group(2).strip()
            val = val.replace('True', 'true').replace('False', 'false').replace('None', 'nullptr')

            if val.startswith('['):
                return [self._indent() + f'auto {var} = {val};']
            if val.startswith('"') or val.startswith("'"):
                return [self._indent() + f'string {var} = {val};']
            if re.match(r'^\d+$', val):
                return [self._indent() + f'int {var} = {val};']
            if re.match(r'^\d+\.\d+$', val):
                return [self._indent() + f'double {var} = {val};']
            if val in ('true', 'false'):
                return [self._indent() + f'bool {var} = {val};']

            return [self._indent() + f'auto {var} = {val};']
        return None

    def _xlate_main(self, line):
        if line == 'if __name__ == "__main__":':
            if not self.seen_main_def:
                self.indent_level += 1
                self.pending_close += 1
                return [self._indent_prev() + 'int main() {']
            else:
                self.skip_until_indent = self.indent_level
                return []
        if line == 'main():' or line == 'def main():':
            self.seen_main_def = True
            self.indent_level += 1
            self.pending_close += 1
            return [self._indent_prev() + 'int main() {']
        return None

    def _xlate_expression(self, line):
        if line.endswith(':') or line.startswith('#') or line.startswith('import'):
            return None
        if '=' in line and not any(kw in line for kw in ('==', '!=', '<=', '>=', 'print', 'input')):
            return None

        line_cpp = line.rstrip(';')
        line_cpp = line_cpp.replace('True', 'true').replace('False', 'false').replace('None', 'nullptr')
        line_cpp = line_cpp.replace(' and ', ' && ').replace(' or ', ' || ').replace(' not ', '!')
        line_cpp = line_cpp.replace(' is not ', ' != ').replace(' is ', ' == ')

        return [self._indent() + line_cpp + ';']

    def _xlate_cond(self, cond):
        cond = cond.strip()
        cond = cond.replace(' and ', ' && ')
        cond = cond.replace(' or ', ' || ')
        cond = cond.replace(' not ', '!')
        cond = cond.replace(' is not ', ' != ')
        cond = cond.replace(' is ', ' == ')
        cond = cond.replace('True', 'true')
        cond = cond.replace('False', 'false')
        return cond

    def _xlate_py_params(self, params_str):
        if not params_str.strip():
            return ''
        result = []
        for param in params_str.split(','):
            param = param.strip()
            if not param:
                continue
            if param == 'self':
                continue
            if ':' in param:
                parts = param.split(':', 1)
                name = parts[0].strip()
                type_hint = parts[1].strip() if len(parts) > 1 else 'auto'
                mapping = {'int': 'int', 'float': 'double', 'str': 'string', 'bool': 'bool'}
                cpp_type = mapping.get(type_hint, 'auto')
                result.append(f'{cpp_type} {name}')
            elif '=' in param:
                parts = param.split('=', 1)
                name = parts[0].strip()
                default = parts[1].strip()
                cpp_type = self._guess_type(default)
                result.append(f'{cpp_type} {name} = {default}')
            else:
                result.append(f'auto {param}')
        return ', '.join(result)

    def _guess_type(self, val):
        if val in ('True', 'False', 'true', 'false'):
            return 'bool'
        if re.match(r'^-?\d+$', val.strip()):
            return 'int'
        if re.match(r'^-?\d+\.\d+$', val.strip()):
            return 'double'
        if val.startswith('"') or val.startswith("'"):
            return 'string'
        return 'auto'

    def _infer_return(self, name):
        if name == 'main':
            return 'int'
        if name in ('add', 'subtract', 'multiply', 'sum', 'count', 'len', 'size'):
            return 'int'
        if name in ('divide', 'average', 'mean'):
            return 'double'
        if name in ('is_valid', 'is_empty', 'check', 'has'):
            return 'bool'
        if name in ('get_name', 'get_text', 'to_string'):
            return 'string'
        return 'void'

    def _indent_prev(self):
        return '    ' * max(0, self.indent_level - 1)

    def _split_args(self, args_str):
        parts = []
        current = ''
        in_str = False
        str_ch = None
        for ch in args_str:
            if in_str:
                current += ch
                if ch == str_ch:
                    in_str = False
            elif ch in ('"', "'"):
                in_str = True
                str_ch = ch
                current += ch
            elif ch == ',':
                parts.append(current.strip())
                current = ''
            else:
                current += ch
        if current.strip():
            parts.append(current.strip())
        return parts
