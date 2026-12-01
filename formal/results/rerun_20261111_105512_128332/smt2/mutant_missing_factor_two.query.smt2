; Wrong Gram coefficient is detected
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () Int)
(declare-fun b () Int)
(assert
 (>= a 0))
(assert
 (<= a 255))
(assert
 (>= b 0))
(assert
 (<= b 255))
(assert
 (and (distinct (* (- a b) (- a b)) (- (+ (* a a) (* b b)) (* a b))) true))
(check-sat)
