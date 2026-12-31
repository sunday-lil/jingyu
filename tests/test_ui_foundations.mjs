import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import vm from 'node:vm'

// Exercise production module bodies with explicit Vue/lifecycle/clock doubles.
const hooks = { mounted: [], unmounted: [] }
const route = { query: {} }
const timers = new Map()
let nextTimer = 0
let reduced = false
const context = vm.createContext({
  ref: value => ({ value }), readonly: value => value,
  computed: getter => ({ get value() { return getter() } }),
  onMounted: cb => hooks.mounted.push(cb), onUnmounted: cb => hooks.unmounted.push(cb),
  useRoute: () => route, Date,
  setInterval: cb => { timers.set(++nextTimer, cb); return nextTimer },
  clearInterval: id => timers.delete(id),
  setTimeout: (cb, delay) => { timers.set(++nextTimer, { cb, delay }); return nextTimer },
  clearTimeout: id => timers.delete(id),
  matchMedia: () => ({ matches: reduced }),
  document: { addEventListener() {}, removeEventListener() {} },
})
function load(path) {
  const source = readFileSync(path, 'utf8').replace(/^import .*\n/gm, '').replace(/export function /g, 'function ')
  vm.runInContext(source, context, { filename: path })
}
load('frontend/src/composables/useIslandTime.js')
for (const [hour, phase] of [[0,'night'],[5,'night'],[6,'dawn'],[9,'dawn'],[10,'day'],[16,'day'],[17,'dusk'],[19,'dusk'],[20,'night'],[23,'night']]) {
  assert.equal(context.phaseAtHour(hour), phase)
}
const clock = context.useIslandTime()
for (const phase of ['dawn', 'day', 'dusk', 'night']) {
  route.query.phase = phase
  assert.equal(clock.phase.value, phase)
}
route.query.phase = 'invalid'
assert.equal(clock.phase.value, context.phaseAtHour(new Date().getHours()))
hooks.mounted.forEach(cb => cb())
assert.equal(timers.size, 1)
hooks.unmounted.forEach(cb => cb())
assert.equal(timers.size, 0)

load('frontend/src/composables/useSeal.js')
const seal = context.useSeal()
seal.stamp('存')
assert.equal(seal.current.value.text, '存')
const first = seal.current.value.id
assert.equal([...timers.values()][0].delay, 1820)
seal.stamp('记')
assert.equal(timers.size, 1)
assert.ok(seal.current.value.id > first)
assert.equal(seal.current.value.text, '记')
;[...timers.values()][0].cb()
assert.equal(seal.current.value, null)
reduced = true
seal.stamp('种')
assert.equal([...timers.values()][0].delay, 1400)
seal.clear()
assert.equal(timers.size, 0)
assert.equal(seal.current.value, null)
console.log('UI_FOUNDATIONS_OK: phase boundaries, overrides, lifecycle, single seal, timing, reduced motion')
