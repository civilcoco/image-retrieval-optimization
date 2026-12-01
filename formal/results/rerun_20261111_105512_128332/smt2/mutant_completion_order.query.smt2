; Concatenating completed blocks in reverse order misplaces results
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(declare-fun i () Int)
(assert
 (= M 32))
(assert
 (>= i 0))
(assert
 (< i 16))
(assert
 (and (distinct (+ i 16) i) true))
(check-sat)
