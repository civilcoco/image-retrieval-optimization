; IEEE-754 binary64 multiplication equals widened uint8 product
; expected: unsat
(set-option :timeout 60000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun pixel_b () (_ BitVec 8))
(declare-fun pixel_a () (_ BitVec 8))
(assert
 (let ((?x75 (bvmul ((_ zero_extend 8) pixel_a) ((_ zero_extend 8) pixel_b))))
(let ((?x42 ((_ to_fp_unsigned 11 53) roundNearestTiesToEven pixel_b)))
(let ((?x24 ((_ to_fp_unsigned 11 53) roundNearestTiesToEven pixel_a)))
(let ((?x18 (fp.mul roundNearestTiesToEven ?x24 ?x42)))
(not (fp.eq ?x18 ((_ to_fp_unsigned 11 53) roundNearestTiesToEven ?x75))))))))
(check-sat)
