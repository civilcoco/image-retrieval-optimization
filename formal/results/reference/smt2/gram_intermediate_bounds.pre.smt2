; Every in-place Gram expression intermediate fits signed 28 bits
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun A () Int)
(declare-fun B () Int)
(declare-fun C () Int)
(assert
 (>= A 0))
(assert
 (<= A 50979600))
(assert
 (>= B 0))
(assert
 (<= B 50979600))
(assert
 (>= C 0))
(assert
 (<= C 50979600))
(check-sat)
