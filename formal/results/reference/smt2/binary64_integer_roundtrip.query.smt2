; All signed 28-bit integers survive binary64 conversion and return
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun signed_integer_28 () (_ BitVec 28))
(assert
 (let ((?x82 ((_ to_fp 11 53) roundNearestTiesToEven signed_integer_28)))
(let ((?x17 ((_ fp.to_sbv 28) roundTowardZero ?x82)))
(and (distinct ?x17 signed_integer_28) true))))
(check-sat)
