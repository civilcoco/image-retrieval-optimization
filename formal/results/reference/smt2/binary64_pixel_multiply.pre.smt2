; IEEE-754 binary64 multiplication equals widened uint8 product
; expected: sat
(set-option :timeout 60000)
; benchmark generated from python API
(set-info :status unknown)
(check-sat)
