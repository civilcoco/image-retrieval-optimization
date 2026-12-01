; Empty requests have no valid query index
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(declare-fun i () Int)
(assert
 (= M 0))
(assert
 (let (($x27049 (>= i 0)))
(and $x27049 (< i M))))
(check-sat)
