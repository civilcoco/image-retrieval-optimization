; uint8 product and squared-difference bounds
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () Int)
(declare-fun b () Int)
(assert
 (>= a 0))
(assert
 (<= a 255))
(assert
 (>= b 0))
(assert
 (<= b 255))
(assert
 (or (< (* a b) 0) (> (* a b) 65025) (< (* (- a b) (- a b)) 0) (> (* (- a b) (- a b)) 65025)))
(check-sat)
