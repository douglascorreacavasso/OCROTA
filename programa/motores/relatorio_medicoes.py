"""Export explicit measurement records, tied to the exact loaded PLY bytes."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


def record(model, indices):
    from visualizador_local import measure_vertices
    if len(indices) != 2:
        raise ValueError('Selecione dois pontos antes de registrar.')
    return dict(created_utc=datetime.now(timezone.utc).isoformat(), **measure_vertices(model, indices))


def export(path, model, records):
    if not records:
        raise ValueError('Nenhuma medição registrada.')
    path = Path(path)
    if path.suffix.lower() not in ('.json', '.csv'):
        raise ValueError('Use a extensão .json ou .csv.')
    meta = dict(schema='ocrota.measurements.v1', model_name=model['model_name'], model_sha256=model['model_sha256'],
                units='m', coordinate_system='camera_x_right_y_down_z_forward',
                caveat='Estimated visible sampled geometry; not independently verified physical dimensions.')
    if path.suffix.lower() == '.json':
        payload = json.dumps(dict(**meta, measurements=records), ensure_ascii=False, indent=2, allow_nan=False)
        with path.open('x', encoding='utf-8') as stream: stream.write(payload+'\n')
    else:
        fields = ['model_name','model_sha256','created_utc','vertex_a','vertex_b','a_x_m','a_y_m','a_z_m','b_x_m','b_y_m','b_z_m','a_radial_m','b_radial_m','distance_m','a_layer','b_layer']
        # Escape model names beginning with spreadsheet formula markers.
        name = meta['model_name']
        if name.lstrip().startswith(('=','+','-','@')) or name.startswith(('\t','\r','\n')): name = "'"+name
        with path.open('x', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream); writer.writerow(fields)
            for r in records:
                a,b = r['points']
                writer.writerow([name,meta['model_sha256'],r['created_utc'],a['vertex_id'],b['vertex_id'],*a['xyz_m'],*b['xyz_m'],a['radial_m'],b['radial_m'],r['distance_m'],a['layer'],b['layer']])
    return path
