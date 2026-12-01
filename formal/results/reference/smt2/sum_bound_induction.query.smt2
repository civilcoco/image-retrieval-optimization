; Accumulator range for any prefix through dimension 784
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun n () Int)
(declare-fun total () Int)
(declare-fun term () Int)
(assert
 (>= n 0))
(assert
 (< n 784))
(assert
 (>= total 0))
(assert
 (<= total (* n 65025)))
(assert
 (>= term 0))
(assert
 (<= term 65025))
(assert
 (or (< (+ total term) 0) (> (+ total term) (* (+ n 1) 65025)) (> (+ total term) 50979600)))
(check-sat)
