; Any-size rank lemma under explicit exact count/rank contracts
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun L () Int)
(declare-fun E () Int)
(declare-fun k () Int)
(declare-fun rank () Int)
(declare-fun relation () Int)
(declare-fun T () Int)
(assert
 (>= L 0))
(assert
 (> E 0))
(assert
 (< L k))
(assert
 (let ((?x29651 (+ L E)))
 (<= k ?x29651)))
(assert
 (>= rank 0))
(assert
 (let (($x26911 (= relation 1)))
 (let (($x17012 (= relation 0)))
 (let (($x28035 (= relation (- 1))))
 (or $x28035 $x17012 $x26911)))))
(assert
 (let (($x28035 (= relation (- 1))))
 (=> $x28035 (< rank L))))
(assert
 (let (($x17012 (= relation 0)))
 (=> $x17012 (and (>= T 0) (< T E) (= rank (+ L T))))))
(assert
 (let (($x26911 (= relation 1)))
 (=> $x26911 (>= rank (+ L E)))))
(assert
 (let (($x28035 (= relation (- 1))))
(let (($x33543 (or $x28035 (and (= relation 0) (< T (- k L))))))
(and (distinct $x33543 (< rank k)) true))))
(check-sat)
