import xml.etree.ElementTree as ET
try:
    tree = ET.parse('window_dump_form.xml')
    for node in tree.getroot().iter('node'):
        text = node.get('text', '')
        desc = node.get('content-desc', '')
        res_id = node.get('resource-id', '')
        if 'foto' in text.lower() or 'foto' in desc.lower() or 'ekle' in text.lower() or 'video' in text.lower() or 'video' in desc.lower() or 'add' in res_id.lower() or 'photo' in res_id.lower():
            print(f"Text: '{text}' | Desc: '{desc}' | ID: {res_id} | Bounds: {node.get('bounds')}")
except Exception as e:
    print(e)
