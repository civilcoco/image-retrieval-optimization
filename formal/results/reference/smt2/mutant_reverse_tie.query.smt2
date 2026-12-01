; Taking the last equal-distance ID violates Top-1 order
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun tie_x () Int)
(declare-fun tie_y () Int)
(assert
 (>= tie_x 0))
(assert
 (>= tie_y 0))
(assert
 (= tie_x tie_y))
(assert
 (or (< tie_x tie_y) (and (= tie_x tie_y) (< 0 1))))
(check-sat)
