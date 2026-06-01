import re

class CppToPython:
    def __init__(self):
        self.indent_level = 0
        self.indent_size = 4
        self.need_main_wrapper = False

    def translate(self, cpp_code):
        self.indent_level = 0
        self.need_main_wrapper = False

        lines = cpp_code.split('\n')
        result = []

        for raw_line in lines:
            stripped = raw_line.strip()

            if not stripped:
                result.append('')
                continue

            outputs = self._translate_line(stripped)
            if outputs:
                for out in outputs:
                    if out is not None:
                        result.append(out)

        if self.need_main_wrapper:
            if result and result[-1] != '':
                result.append('')
            result.append('if __name__ == "__main__":')
            result.append('    main()')

        return '\n'.join(result)

    def _translate_line(self, line):
        results = []
        indent = self._get_indent()

        if line.startswith('#'):
            return self._handle_include(line)

        if line.startswith('//'):
            return [indent + '#' + line[2:]]

        if '/*' in line:
            line_c = line.replace('/*', '#').replace('*/', '')
            return [indent + line_c]

        if line == '{':
            self.indent_level += 1
            return []

        if line == '}':
            self.indent_level = max(0, self.indent_level - 1)
            return []

        if line == '};':
            self.indent_level = max(0, self.indent_level - 1)
            return []

        if line.startswith('}'):
            self.indent_level = max(0, self.indent_level - 1)
            rest = line[1:].strip()
            if rest and rest != ';':
                return self._translate_line(rest)
            return []

        if line in ('public:', 'private:', 'protected:'):
            return []

        if line.startswith('using namespace'):
            return []

        out = self._try_main(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_class(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_function(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_if(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_else(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_for(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_while(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_cout(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_cin(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_return(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        out = self._try_var_decl(line)
        if out is not None:
            return out if isinstance(out, list) else [out]

        return [indent + line]

    def _get_indent(self):
        return ' ' * (self.indent_level * self.indent_size)

    def _handle_include(self, line):
        m = re.match(r'#include\s*[<"](.+)[>"]', line)
        if m:
            lib = m.group(1)
            mapping = {'cmath': 'import math', 'ctime': 'import time'}
            if lib in mapping:
                return [mapping[lib]]
        return []

    def _try_main(self, line):
        m = re.match(r'int\s+main\s*\([^)]*\)\s*\{?\s*(.*)$', line)
        if m:
            self.need_main_wrapper = True
            self.indent_level += 1
            body = m.group(1).strip().rstrip('}')
            if body:
                return ['def main():'] + self._translate_inline_body(body)
            return 'def main():'
        return None

    def _try_class(self, line):
        m = re.match(r'class\s+(\w+)\s*\{?\s*$', line)
        if m:
            self.indent_level += 1
            return self._get_indent_prev() + f'class {m.group(1)}:'
        return None

    def _try_function(self, line):
        m = re.match(r'(static\s+|virtual\s+|const\s+)*(void|int|float|double|char|bool|long|short|unsigned|auto|string|std::string|\w+[\*&]?)\s+(\w+)\s*\(([^)]*)\)\s*\{?\s*(.*)$', line)
        if m:
            func_name = m.group(3)
            params_str = m.group(4)
            body = m.group(5).strip().rstrip('}')
            py_params = self._xlate_params(params_str)
            self.indent_level += 1
            if body:
                return [self._get_indent_prev() + f'def {func_name}({py_params}):'] + self._translate_inline_body(body)
            return self._get_indent_prev() + f'def {func_name}({py_params}):'
        return None

    def _try_if(self, line):
        m = re.match(r'if\s*\((.+)\)\s*\{?\s*(.*)$', line)
        if m:
            cond = self._xlate_cond(m.group(1))
            body = m.group(2).strip().rstrip('}')
            self.indent_level += 1
            if body:
                return [self._get_indent_prev() + f'if {cond}:'] + self._translate_inline_body(body)
            return self._get_indent_prev() + f'if {cond}:'
        return None

    def _try_else(self, line):
        m = re.match(r'else\s+if\s*\((.+)\)\s*\{?\s*$', line)
        if m:
            cond = self._xlate_cond(m.group(1))
            self.indent_level += 1
            return [self._get_indent_prev() + f'elif {cond}:']

        if line.strip() in ('else', 'else:', 'else:{') or line == 'else {':
            self.indent_level += 1
            return [self._get_indent_prev() + 'else:']

        if line.startswith('else ') or line.startswith('else{'):
            self.indent_level += 1
            return [self._get_indent_prev() + 'else:']
        return None

    def _try_for(self, line):
        m = re.match(r'for\s*\(\s*int\s+(\w+)\s*=\s*(\d+)\s*;\s*\1\s*<\s*(\w+)\s*;\s*(\+\+\1|\1\+\+)\s*\)\s*\{?\s*(.*)$', line)
        if m:
            var = m.group(1)
            limit = m.group(3)
            body = m.group(5).strip().rstrip('}')
            self.indent_level += 1
            if body:
                return [self._get_indent_prev() + f'for {var} in range({limit}):'] + self._translate_inline_body(body)
            return self._get_indent_prev() + f'for {var} in range({limit}):'

        m = re.match(r'for\s*\(\s*int\s+(\w+)\s*=\s*(\w+)\s*;\s*\1\s*<\s*(\w+)\s*;\s*(\+\+\1|\1\+\+|\+\+ *\1|\1 *\+\+)\s*\)\s*\{?\s*(.*)$', line)
        if m:
            var = m.group(1)
            start = m.group(2)
            limit = m.group(3)
            body = m.group(5).strip().rstrip('}')
            self.indent_level += 1
            if body:
                return [self._get_indent_prev() + f'for {var} in range({start}, {limit}):'] + self._translate_inline_body(body)
            return self._get_indent_prev() + f'for {var} in range({start}, {limit}):'

        m = re.match(r'for\s*\(\s*(\w+)\s+(\w+)\s*:\s*(\w+)\s*\)\s*\{?\s*(.*)$', line)
        if m:
            var = m.group(2)
            container = m.group(3)
            body = m.group(4).strip().rstrip('}')
            self.indent_level += 1
            if body:
                return [self._get_indent_prev() + f'for {var} in {container}:'] + self._translate_inline_body(body)
            return self._get_indent_prev() + f'for {var} in {container}:'
        return None

    def _try_while(self, line):
        m = re.match(r'while\s*\((.+)\)\s*\{?\s*(.*)$', line)
        if m:
            cond = self._xlate_cond(m.group(1))
            body = m.group(2).strip().rstrip('}')
            self.indent_level += 1
            if body:
                return [self._get_indent_prev() + f'while {cond}:'] + self._translate_inline_body(body)
            return self._get_indent_prev() + f'while {cond}:'
        return None

    def _try_cout(self, line):
        if 'cout' not in line:
            return None

        has_endl = 'endl' in line
        line_clean = line.rstrip(';')
        parts = [p.strip() for p in re.split(r'<<', line_clean)]

        values = []
        for p in parts:
            if p in ('cout', 'std::cout', 'endl', 'std::endl'):
                continue
            if not p:
                continue
            if (p.startswith('"') and p.endswith('"')) or (p.startswith("'") and p.endswith("'")):
                values.append(p)
            else:
                v = p.rstrip(';').strip()
                if v and v not in ('endl', 'std::endl'):
                    values.append(v)

        if not values:
            return self._get_indent() + 'print()'

        expr = ', '.join(values)
        if has_endl:
            return self._get_indent() + f'print({expr})'
        else:
            return self._get_indent() + f'print({expr}, end=" ")'

    def _try_cin(self, line):
        if 'cin' not in line:
            return None

        line_clean = line.rstrip(';')
        parts = [p.strip() for p in re.split(r'>>', line_clean)]
        vars_list = [p for p in parts if p and p not in ('cin', 'std::cin')]

        if vars_list:
            var = vars_list[0]
            return self._get_indent() + f'{var} = input()'
        return None

    def _try_return(self, line):
        m = re.match(r'return\s*(.*?)\s*;?\s*$', line)
        if m:
            val = m.group(1).rstrip(';').strip()
            if val:
                return self._get_indent() + f'return {val}'
            return self._get_indent() + 'return'
        return None

    def _try_var_decl(self, line):
        cpp_types = r'(int|float|double|char|bool|long|short|unsigned\s+int|string|std::string|auto|void\s*\*)'

        m = re.match(cpp_types + r'\s+(\w+)\s*=\s*(.+?)\s*;\s*$', line)
        if m:
            var = m.group(2)
            val = m.group(3).replace('true', 'True').replace('false', 'False').replace('nullptr', 'None').replace('NULL', 'None')
            return self._get_indent() + f'{var} = {val}'

        m = re.match(cpp_types + r'\s+(\w+)\s*;\s*$', line)
        if m:
            var = m.group(2)
            return self._get_indent() + f'{var} = None'

        m = re.match(r'const\s+(\w+)\s+(\w+)\s*=\s*(.+?)\s*;\s*$', line)
        if m:
            return self._get_indent() + f'{m.group(2).upper()} = {m.group(3)}'

        return None

    def _xlate_params(self, params_str):
        if not params_str.strip():
            return ''
        result = []
        for param in params_str.split(','):
            param = param.strip()
            if not param:
                continue
            parts = param.split()
            if len(parts) >= 2:
                result.append(parts[-1].rstrip('&*'))
            else:
                result.append(param)
        return ', '.join(result)

    def _xlate_cond(self, cond):
        cond = cond.strip()
        cond = cond.replace('&&', ' and ')
        cond = cond.replace('||', ' or ')
        cond = cond.replace('!=', ' != ')
        cond = cond.replace('==', ' == ')
        cond = cond.replace('<=', ' <= ')
        cond = cond.replace('>=', ' >= ')
        cond = cond.replace('true', 'True')
        cond = cond.replace('false', 'False')
        cond = cond.replace('  ', ' ')
        return cond.strip()

    def _get_indent_prev(self):
        return ' ' * (max(0, self.indent_level - 1) * self.indent_size)

    def _translate_inline_body(self, body):
        results = []
        for stmt in body.split(';'):
            stmt = stmt.strip()
            if not stmt or stmt == '}':
                continue
            if stmt.startswith('return '):
                val = stmt[7:].strip()
                if val:
                    results.append(self._get_indent() + f'return {val}')
                else:
                    results.append(self._get_indent() + 'return')
            elif 'cout' in stmt and '<<' in stmt:
                out = self._try_cout(stmt + ';')
                if out:
                    results.append(out[0] if isinstance(out, list) else out)
            else:
                results.append(self._get_indent() + stmt)
        return results
