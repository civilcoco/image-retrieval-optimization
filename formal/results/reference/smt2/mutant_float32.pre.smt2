; Replacing binary64 by binary32 loses integer information
; expected: sat
(set-option :timeout 30000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun signed_integer_28 () (_ BitVec 28))
(assert
 (bvsge signed_integer_28 (_ bv16777217 28)))
(assert
 (bvsle signed_integer_28 (_ bv50979600 28)))
(check-sat)
