; Distinct batch starts cannot contain the same query
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun first () Int)
(declare-fun second () Int)
(assert
 (>= first 0))
(assert
 (>= second 0))
(assert
 (= (mod first 16) 0))
(assert
 (= (mod second 16) 0))
(assert
 (and (distinct first second) true))
(check-sat)
