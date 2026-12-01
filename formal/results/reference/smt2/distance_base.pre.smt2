; Empty-vector invariant D=A+B-2C
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun D () Int)
(declare-fun A () Int)
(declare-fun B () Int)
(declare-fun C () Int)
(assert
 (= D 0))
(assert
 (= A 0))
(assert
 (= B 0))
(assert
 (= C 0))
(check-sat)
