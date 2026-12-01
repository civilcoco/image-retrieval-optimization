; Ordered map/concatenation restores the original query position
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
