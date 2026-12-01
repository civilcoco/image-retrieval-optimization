; Using floor division for the number of blocks loses queries
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(declare-fun i () Int)
(assert
 (> M 0))
(assert
 (<= M 128))
(assert
 (>= i 0))
(assert
 (< i M))
(assert
 (>= i (* (div M 16) 16)))
(check-sat)
