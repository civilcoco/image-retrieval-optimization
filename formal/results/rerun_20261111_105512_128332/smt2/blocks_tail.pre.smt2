; Last block ends exactly at M, including nonmultiples of 16
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(assert
 (> M 0))
(check-sat)
