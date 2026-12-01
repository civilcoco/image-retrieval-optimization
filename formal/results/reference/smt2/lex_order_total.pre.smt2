; Distinct IDs yield a strict total order for (distance, ID)
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun ib () Int)
(declare-fun ia () Int)
(assert
 (and (distinct ia ib) true))
(check-sat)
