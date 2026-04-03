#!/usr/bin/env python3
"""sqlfmt - SQL formatter and prettifier.

Format SQL queries with proper indentation, keyword uppercasing, and alignment.

Usage:
    sqlfmt "SELECT * FROM users WHERE id = 1"
    sqlfmt query.sql
    echo "select a,b from t where x=1 order by a" | sqlfmt -
    sqlfmt "SELECT..." --compact
    sqlfmt "SELECT..." --lower
"""
import argparse
import re
import sys

KEYWORDS = {
    'SELECT','FROM','WHERE','AND','OR','NOT','IN','ON','AS','JOIN',
    'LEFT','RIGHT','INNER','OUTER','FULL','CROSS','NATURAL',
    'ORDER','BY','GROUP','HAVING','LIMIT','OFFSET','UNION','ALL',
    'INSERT','INTO','VALUES','UPDATE','SET','DELETE','CREATE','TABLE',
    'ALTER','DROP','INDEX','VIEW','IF','EXISTS','PRIMARY','KEY',
    'FOREIGN','REFERENCES','CONSTRAINT','UNIQUE','DEFAULT','NULL',
    'NOT','AUTO_INCREMENT','CASCADE','DISTINCT','BETWEEN','LIKE',
    'IS','CASE','WHEN','THEN','ELSE','END','COUNT','SUM','AVG',
    'MIN','MAX','COALESCE','CAST','EXTRACT','WITH','RECURSIVE',
    'RETURNING','EXCEPT','INTERSECT','FETCH','FIRST','NEXT','ROWS',
    'ONLY','WINDOW','OVER','PARTITION','RANK','ROW_NUMBER','DENSE_RANK',
    'LAG','LEAD','ASC','DESC','NULLS','LAST','LATERAL','MATERIALIZED',
    'TEMPORARY','TEMP','REPLACE','TRUNCATE','EXPLAIN','ANALYZE',
    'BEGIN','COMMIT','ROLLBACK','SAVEPOINT','GRANT','REVOKE',
}

MAJOR_CLAUSES = {
    'SELECT','FROM','WHERE','GROUP BY','ORDER BY','HAVING',
    'LIMIT','OFFSET','INSERT INTO','VALUES','UPDATE','SET',
    'DELETE FROM','CREATE TABLE','ALTER TABLE','DROP TABLE',
    'JOIN','LEFT JOIN','RIGHT JOIN','INNER JOIN','OUTER JOIN',
    'FULL JOIN','CROSS JOIN','UNION','UNION ALL','EXCEPT',
    'INTERSECT','WITH','RETURNING','FETCH','WINDOW',
}

INDENT_AFTER = {'SELECT','SET','VALUES'}
LOGICAL_OPS = {'AND','OR'}


def tokenize(sql: str) -> list[str]:
    """Split SQL into tokens preserving strings and identifiers."""
    tokens = []
    i = 0
    while i < len(sql):
        # Skip whitespace
        if sql[i].isspace():
            i += 1
            continue
        
        # String literal
        if sql[i] in ("'", '"'):
            quote = sql[i]
            j = i + 1
            while j < len(sql):
                if sql[j] == quote:
                    if j + 1 < len(sql) and sql[j+1] == quote:
                        j += 2
                    else:
                        break
                j += 1
            tokens.append(sql[i:j+1])
            i = j + 1
            continue
        
        # Parentheses and operators
        if sql[i] in '(),;':
            tokens.append(sql[i])
            i += 1
            continue
        
        # Multi-char operators
        if i + 1 < len(sql) and sql[i:i+2] in ('!=','<>','>=','<=','||','::'):
            tokens.append(sql[i:i+2])
            i += 2
            continue
        
        if sql[i] in '=<>+-*/%':
            tokens.append(sql[i])
            i += 1
            continue
        
        # Word
        j = i
        while j < len(sql) and not sql[j].isspace() and sql[j] not in "(),;=<>+-*/%'\"":
            j += 1
        tokens.append(sql[i:j])
        i = j
    
    return tokens


def format_sql(sql: str, uppercase: bool = True, indent: str = "  ") -> str:
    """Format SQL with proper indentation."""
    tokens = tokenize(sql.strip())
    if not tokens:
        return ""
    
    lines = []
    current_line = []
    depth = 0
    i = 0
    
    while i < len(tokens):
        tok = tokens[i]
        tok_upper = tok.upper()
        
        # Check for two-word clauses
        two_word = ""
        if i + 1 < len(tokens):
            two_word = f"{tok_upper} {tokens[i+1].upper()}"
        
        display = tok_upper if (uppercase and tok_upper in KEYWORDS) else tok
        if not uppercase and tok_upper in KEYWORDS:
            display = tok.lower()
        
        if two_word in MAJOR_CLAUSES:
            if current_line:
                lines.append((depth, " ".join(current_line)))
            display2 = two_word if uppercase else two_word.lower()
            current_line = [display2]
            i += 2
            continue
        elif tok_upper in MAJOR_CLAUSES:
            if current_line:
                lines.append((depth, " ".join(current_line)))
            current_line = [display]
            i += 1
            continue
        elif tok_upper in LOGICAL_OPS:
            if current_line:
                lines.append((depth + 1, " ".join(current_line)))
            current_line = [display]
            i += 1
            continue
        elif tok == '(':
            depth += 1
            current_line.append(tok)
            i += 1
            continue
        elif tok == ')':
            depth = max(0, depth - 1)
            current_line.append(tok)
            i += 1
            continue
        elif tok == ',':
            current_line.append(tok)
            # Newline after comma in SELECT
            if lines and any(l[1].lstrip().startswith(('SELECT','select')) for l in lines[-1:]):
                lines.append((depth + 1, " ".join(current_line)))
                current_line = []
            i += 1
            continue
        else:
            current_line.append(display)
            i += 1
    
    if current_line:
        lines.append((depth, " ".join(current_line)))
    
    return "\n".join(f"{indent * d}{text}" for d, text in lines)


def cmd_format(args):
    if args.input == "-":
        sql = sys.stdin.read()
    elif args.input.endswith('.sql'):
        with open(args.input) as f:
            sql = f.read()
    else:
        sql = args.input
    
    uppercase = not args.lower
    result = format_sql(sql, uppercase=uppercase)
    print(result)


def main():
    parser = argparse.ArgumentParser(description="SQL formatter")
    parser.add_argument("input", help="SQL string, file, or - for stdin")
    parser.add_argument("--lower", action="store_true", help="Lowercase keywords")
    parser.add_argument("--indent", default="  ", help="Indent string")
    args = parser.parse_args()
    cmd_format(args)


if __name__ == "__main__":
    main()
