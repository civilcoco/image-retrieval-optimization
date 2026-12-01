; Every query in any nonempty request belongs to a valid batch=16 block
; expected: sat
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
(check-sat)
