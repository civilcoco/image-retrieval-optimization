; Unrestricted integer coordinate identity
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () Int)
(declare-fun a () Int)
(assert
 (and (distinct (* (- a b) (- a b)) (- (+ (* a a) (* b b)) (* (* 2 a) b))) true))
(check-sat)
