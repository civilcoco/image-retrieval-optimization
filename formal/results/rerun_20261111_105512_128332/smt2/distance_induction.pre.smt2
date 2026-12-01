; Preserve distance identity when appending an arbitrary integer coordinate
; expected: sat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun C () Int)
(declare-fun B () Int)
(declare-fun A () Int)
(declare-fun D () Int)
(assert
 (= D (- (+ A B) (* 2 C))))
(check-sat)
