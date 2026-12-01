; Empty accumulator is in the sum bound
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun n () Int)
(declare-fun total () Int)
(assert
 (= n 0))
(assert
 (= total 0))
(assert
 (or (< total 0) (> total (* n 65025))))
(check-sat)
