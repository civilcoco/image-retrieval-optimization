; Lexicographic distance/ID order is transitive
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun ib () Int)
(declare-fun ia () Int)
(declare-fun db () Int)
(declare-fun da () Int)
(declare-fun ic () Int)
(declare-fun dc () Int)
(assert
 (or (< da db) (and (= da db) (< ia ib))))
(assert
 (or (< db dc) (and (= db dc) (< ib ic))))
(assert
 (not (or (< da dc) (and (= da dc) (< ia ic)))))
(check-sat)
