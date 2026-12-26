import test from 'node:test';
import assert from 'node:assert/strict';

test('order history sorting keeps newest orders first', () => {
  const orders = [{ id: 'old', created_at: 10 }, { id: 'new', created_at: 20 }];
  const sorted = [...orders].sort((a, b) => b.created_at - a.created_at);
  assert.deepEqual(sorted.map(order => order.id), ['new', 'old']);
});

test('user-visible order statuses use readable labels', () => {
  const label = status => status.replaceAll('_', ' ').toLowerCase().replace(/\b\w/g, c => c.toUpperCase());
  assert.equal(label('OUT_FOR_DELIVERY'), 'Out For Delivery');
});
