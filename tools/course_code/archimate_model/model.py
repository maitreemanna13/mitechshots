"""A small ArchiMate model as data: check the relationships, trace impact, export the exchange format. Northmoor Bank is fictional."""
import xml.etree.ElementTree as ET

ELEMENTS = {  # id -> (type, name)
    'p1': ('BusinessProcess', 'Report liquidity'), 'p2': ('BusinessProcess', 'Grant credit'),
    'b1': ('BusinessObject', 'Account'), 'b2': ('BusinessObject', 'Liquidity position'),
    'a1': ('ApplicationComponent', 'Account pipeline'), 'a2': ('ApplicationComponent', 'Liquidity pipeline'), 'a3': ('ApplicationComponent', 'Credit scoring'),
    'd1': ('DataObject', 'account table'), 'd2': ('DataObject', 'liquidity table'),
    't1': ('Node', 'Lakehouse cluster'), 't2': ('Node', 'Scoring server'),
}
RELATIONS = [  # (type, source, target, kind of access)
    ('Serving', 'a2', 'p1', None), ('Serving', 'a3', 'p2', None),
    ('Serving', 't1', 'a1', None), ('Serving', 't1', 'a2', None), ('Serving', 't2', 'a3', None),
    ('Access', 'a1', 'd1', 'Write'), ('Access', 'a2', 'd1', 'Read'), ('Access', 'a3', 'd1', 'Read'), ('Access', 'a2', 'd2', 'Write'),
    ('Realization', 'd1', 'b1', None), ('Realization', 'd2', 'b2', None),
    ('Access', 'p1', 'b2', 'Read'), ('Access', 'p2', 'b1', 'Read'),
]
# A small part of what ArchiMate allows: enough for this model, and stricter than the full specification.
ALLOWED = {('Serving', 'ApplicationComponent', 'BusinessProcess'), ('Serving', 'Node', 'ApplicationComponent'),
           ('Access', 'ApplicationComponent', 'DataObject'), ('Access', 'BusinessProcess', 'BusinessObject'),
           ('Realization', 'DataObject', 'BusinessObject')}


def problems(elements=ELEMENTS, relations=RELATIONS):
    out = []
    for kind, s, t, access in relations:
        if s not in elements or t not in elements:
            out.append(f'{kind} {s} to {t}: unknown element')
        elif (kind, elements[s][0], elements[t][0]) not in ALLOWED:
            out.append(f'{kind} from {elements[s][1]} to {elements[t][1]}: not in our subset')
    linked = {x for _, s, t, _ in relations for x in (s, t)}
    return out + [f'{elements[e][1]}: linked to nothing' for e in elements if e not in linked]


def affected(start, relations=RELATIONS):
    """Everything that suffers when `start` fails. Data depends on its writer, and a reader depends on the data."""
    hit, todo = {start}, [start]
    while todo:
        x = todo.pop()
        for kind, s, t, access in relations:
            nxt = t if s == x and access != 'Read' else s if t == x and access == 'Read' else None
            if nxt and nxt not in hit:
                hit.add(nxt)
                todo.append(nxt)
    return hit - {start}


NS, XSI = 'http://www.opengroup.org/xsd/archimate/3.0/', 'http://www.w3.org/2001/XMLSchema-instance'


def export(name='Northmoor liquidity'):
    """The Open Group model exchange format, so that other tools can open the model."""
    ET.register_namespace('', NS)
    ET.register_namespace('xsi', XSI)

    def add(parent, tag, text=None, **attributes):
        e = ET.SubElement(parent, f'{{{NS}}}{tag}', {k.replace('xsi_', f'{{{XSI}}}'): v for k, v in attributes.items()})
        if text:
            e.text = text
            e.set('{http://www.w3.org/XML/1998/namespace}lang', 'en')
        return e
    root = ET.Element(f'{{{NS}}}model', {'identifier': 'id-model'})
    add(root, 'name', name)
    elements = add(root, 'elements')
    for i, (kind, label) in ELEMENTS.items():
        add(add(elements, 'element', identifier=f'id-{i}', xsi_type=kind), 'name', label)
    relationships = add(root, 'relationships')
    for n, (kind, s, t, access) in enumerate(RELATIONS, 1):
        extra = {'accessType': access} if access else {}
        add(relationships, 'relationship', identifier=f'id-r{n}', source=f'id-{s}', target=f'id-{t}', xsi_type=kind, **extra)
    ET.indent(root)
    return ET.tostring(root, encoding='unicode')
