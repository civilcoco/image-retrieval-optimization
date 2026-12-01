; Preserve distance identity when appending an arbitrary integer coordinate
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun C () Int)
(declare-fun B () Int)
(declare-fun A () Int)
(declare-fun D () Int)
(declare-fun b () Int)
(declare-fun a () Int)
(assert
 (= D (- (+ A B) (* 2 C))))
(assert
 (let ((?x31 (- (+ (+ A (* a a)) (+ B (* b b))) (* 2 (+ C (* a b))))))
(and (distinct (+ D (* (- a b) (- a b))) ?x31) true)))
(check-sat)
