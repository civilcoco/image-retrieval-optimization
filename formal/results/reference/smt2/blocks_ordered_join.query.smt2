; Ordered map/concatenation restores the original query position
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(declare-fun i () Int)
(assert
 (> M 0))
(assert
 (>= i 0))
(assert
 (< i M))
(assert
 (or (and (distinct (+ (* (div i 16) 16) (mod i 16)) i) true) (< (mod i 16) 0) (>= (mod i 16) 16)))
(check-sat)
