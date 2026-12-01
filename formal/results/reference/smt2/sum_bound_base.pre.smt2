; Empty accumulator is in the sum bound
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun n () Int)
(declare-fun total () Int)
(assert
 (= n 0))
(assert
 (= total 0))
(check-sat)
