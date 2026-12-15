"""Read a generated DAG file without Airflow: parse it and list task ids and dependency edges."""
import ast


def edges(source):
    tree = ast.parse(source)
    tasks, found = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            for kw in node.value.keywords:
                if kw.arg == 'task_id':
                    tasks.append(kw.value.value)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.BinOp):
            chain, n = [], node.value
            while isinstance(n, ast.BinOp) and isinstance(n.op, ast.RShift):
                chain.insert(0, n.right.id)
                n = n.left
            chain.insert(0, n.id)
            found.update(zip(chain, chain[1:]))
    return sorted(tasks), sorted(found)
