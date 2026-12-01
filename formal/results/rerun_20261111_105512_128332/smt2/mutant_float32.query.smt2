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
(assert
 (let ((?x32370 ((_ to_fp 8 24) roundNearestTiesToEven signed_integer_28)))
(let ((?x33727 ((_ fp.to_sbv 28) roundTowardZero ?x32370)))
(and (distinct ?x33727 signed_integer_28) true))))
(check-sat)
