; Last block ends exactly at M, including nonmultiples of 16
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(assert
 (> M 0))
(assert
 (let ((?x29937 (mod M 16)))
(let ((?x26892 (ite (= ?x29937 0) 16 ?x29937)))
(and (distinct (+ (* (div (- M 1) 16) 16) ?x26892) M) true))))
(check-sat)
