; Every query in any nonempty request belongs to a valid batch=16 block
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun M () Int)
(declare-fun i () Int)
(assert
 (> M 0))
(assert
 (>= i 0))
(assert
 (< i M))
(assert
 (let ((?x25292 (div i 16)))
(let ((?x25246 (* ?x25292 16)))
(let ((?x25973 (+ ?x25246 16)))
(let ((?x30492 (ite (< ?x25973 M) ?x25973 M)))
(let (($x11913 (and (>= ?x25246 0) (< ?x25246 M) (= (mod ?x25246 16) 0) (<= ?x25246 i) (< i ?x30492))))
(not $x11913)))))))
(check-sat)
