"""Validate schema and row types without removing revision history."""
import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import StringIO


def errors(row, spec):
    result = []
    for col in spec['columns']:
        name, kind = col['name'], col['type']
        value = row[name]
        if value is None or not value.strip():
            if not col['nullable']:
                result.append(f'REQUIRED:{name}')
            continue
        try:
            if kind == 'integer':
                number = int(value)
                if name in {'quantity', 'available_quantity'} and (number < 0 or (name == 'quantity' and number == 0)):
                    result.append(f'RANGE:{name}')
            elif kind == 'decimal':
                number = Decimal(value)
                if not number.is_finite():
                    raise ValueError('nonfinite')
                if number < 0 or (name == 'usd_per_unit' and number == 0):
                    result.append(f'RANGE:{name}')
            elif kind == 'date':
                date.fromisoformat(value)
            elif kind == 'timestamp':
                if datetime.fromisoformat(value).utcoffset() is None:
                    raise ValueError('missing offset')
            elif kind == 'boolean':
                if value not in {'true', 'false'}:
                    raise ValueError('invalid boolean')
            elif kind != 'string':
                raise ValueError('unknown type')
        except (ValueError, InvalidOperation):
            result.append(f'TYPE:{name}')
    return result


def partition(data, spec, expected_rows):
    reader = csv.DictReader(StringIO(data.decode('utf-8'), newline=''), strict=True)
    columns = [c['name'] for c in spec['columns']]
    if reader.fieldnames != columns:
        raise ValueError('Header mismatch')
    accepted, rejected = [], []
    for index, row in enumerate(reader, 1):
        if None in row or any(v is None for v in row.values()):
            issues = ['ROW_WIDTH']
        else:
            issues = errors(row, spec)
        item = {'row_number': index, 'record': {str(k): v for k, v in row.items()}}
        if issues:
            rejected.append(dict(item, reasons=issues))
        else:
            accepted.append(item)
    if len(accepted) + len(rejected) != expected_rows:
        raise ValueError('Row count mismatch')
    return accepted, rejected
