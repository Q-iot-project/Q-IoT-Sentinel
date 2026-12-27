import test from 'node:test'
import assert from 'node:assert/strict'
import { endpoints, normalizeSection, fetchSection, formatTimestamp } from '../src/api.js'
import evaluation from '../src/evaluation.json' with { type: 'json' }
import envelope from '../src/envelope_results.json' with { type: 'json' }

test('device registry handles casing and missing status', () => {
  const devices = [{ device_id: 'device01', status: 'online' }, { status: 'OFFLINE' }, {}]
  assert.deepEqual(normalizeSection('devices', { devices }).map(d => d.status),
    ['Online', 'Offline', 'Unknown'])
})

test('v0.2 reading retains link to prediction and strips private fields', () => {
  const reading = { device_id: 'device01', sensor_id: 'temp_sensor_01',
    sensor_type: 'temperature', unit: 'C', value: 0, timestamp: 1795800000, id: 4 }
  for (const msg of [reading, { ...reading, message_id: 'optional' }]) {
    const record = { ...msg, signature: 'redacted', private_key: 'redacted' }
    for (const payload of [[record], { readings: [record] }, { records: [record] }]) {
      assert.deepEqual(normalizeSection('readings', payload), [msg])
    }
  }
  assert.throws(() => normalizeSection('readings', [{ ...reading, value: NaN }]))
})

test('prediction source and score survive without ground truth', () => {
  const item = { prediction_id: 'test-1', telemetry_id: 7, device_id: 'device01',
    model_type: 'Classical ML', model_version: 'sensor-rf-v1', source: 'sensor',
    timestamp: '2026-12-26T15:25:12.012345Z', prediction: 'Attack', score: 0.92 }
  assert.deepEqual(normalizeSection('detections', { detections: [
    { ...item, ground_truth_label: 'attack', severity: 'High' }
  ] }), [item])
  assert.equal(formatTimestamp(item.timestamp), '2026-12-26 15:25:12.012 UTC')
  assert.throws(() => normalizeSection('detections', [{ ...item, prediction: null }]))
})

test('empty, missing, malformed and unknown sources are distinct', () => {
  assert.deepEqual(normalizeSection('alerts', { alerts: [] }), [])
  assert.throws(() => normalizeSection('alerts', { events: [] }))
  assert.throws(() => normalizeSection('events', [null]))
  assert.throws(() => normalizeSection('other', []))
})

test('read-only filtered requests propagate errors without demo fallback', async t => {
  const saved = endpoints.detections
  t.after(() => { endpoints.detections = saved })
  endpoints.detections = '/api/detections'
  const fetch = t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, '/api/detections?source=network')
    assert.equal(options.method, 'GET')
    assert.deepEqual(options.headers, { Accept: 'application/json' })
    return Response.json({ detections: [] })
  })
  assert.deepEqual(await fetchSection('detections', undefined, 'network'), [])
  fetch.mock.mockImplementation(async () => new Response(null, { status: 401 }))
  await assert.rejects(fetchSection('detections'), /HTTP 401/)
  endpoints.detections = ''
  await assert.rejects(fetchSection('detections'), /not configured/)
})

test('benchmark import keeps median, p95 and overhead', () => {
  const items = normalizeSection('pqcBenchmarks', envelope)
  assert.deepEqual(items, envelope.benchmarks)
  for (const row of items) assert.equal(row.output_bytes - row.input_bytes, row.overhead_bytes)
  assert.throws(() => normalizeSection('pqcBenchmarks', [{}]))
})

test('paired research metrics remain separate from both holdouts', () => {
  assert.equal(evaluation.groups.length, 3)
  for (const group of evaluation.groups) {
    assert.equal(group.rows.length, 2)
    for (const row of group.rows) {
      for (const name of ['accuracy', 'precision', 'recall', 'f1_score', 'false_positive_rate']) {
        assert.ok(Number.isFinite(row[name]) && row[name] >= 0 && row[name] <= 1)
      }
      assert.ok(row.batch_ms > 0)
    }
  }
  assert.equal(evaluation.groups[0].rows[1].accuracy, 0.764)
})
