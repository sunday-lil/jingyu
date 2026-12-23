import assert from 'node:assert/strict'
import { mergePlaybackIntervals, coveredPlaybackSeconds } from '../frontend/src/player/controller.js'

let heard = []
heard = mergePlaybackIntervals(heard, 0, 8)
heard = mergePlaybackIntervals(heard, 8, 12) // adjacent natural playback
assert.deepEqual(heard, [[0, 12]])
heard = mergePlaybackIntervals(heard, 4, 10) // replay overlapping interval; no double count
assert.deepEqual(heard, [[0, 12]])
assert.equal(coveredPlaybackSeconds(heard), 12)
heard = mergePlaybackIntervals(heard, 20, 25) // seek gap is not bridged
assert.deepEqual(heard, [[0, 12], [20, 25]])
assert.equal(coveredPlaybackSeconds(heard), 17)
heard = mergePlaybackIntervals(heard, 25.1, 28) // tiny scheduling gap is merged once
assert.deepEqual(heard, [[0, 12], [20, 28]])
assert.equal(coveredPlaybackSeconds(heard), 20)
assert.equal(coveredPlaybackSeconds([[0, 89.99]]) / 100 >= 0.9, false)
assert.equal(coveredPlaybackSeconds([[0, 90]]) / 100 >= 0.9, true)
console.log('PLAYER_INTERVALS_OK')
