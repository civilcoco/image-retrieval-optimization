; Distinct IDs yield a strict total order for (distance, ID)
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun ib () Int)
(declare-fun ia () Int)
(declare-fun da () Int)
(declare-fun db () Int)
(assert
 (and (distinct ia ib) true))
(assert
 (let (($x25984 (xor (or (< da db) (and (= da db) (< ia ib))) (or (< db da) (and (= db da) (< ib ia))))))
(not $x25984)))
(check-sat)
