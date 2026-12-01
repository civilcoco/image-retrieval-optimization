; Every in-place Gram expression intermediate fits signed 28 bits
; expected: unsat
(set-option :timeout 15000)
; benchmark generated from python API
(set-info :status unknown)
(declare-fun A () Int)
(declare-fun B () Int)
(declare-fun C () Int)
(assert
 (>= A 0))
(assert
 (<= A 50979600))
(assert
 (>= B 0))
(assert
 (<= B 50979600))
(assert
 (>= C 0))
(assert
 (<= C 50979600))
(assert
 (let (($x19 (or (< (+ (+ (* (- 2) C) B) A) (- 101959200)) (> (+ (+ (* (- 2) C) B) A) 101959200) (<= (+ (+ (* (- 2) C) B) A) (- 134217728)) (>= (+ (+ (* (- 2) C) B) A) 134217728))))
(let (($x25 (or (< (+ (* (- 2) C) B) (- 101959200)) (> (+ (* (- 2) C) B) 101959200) (<= (+ (* (- 2) C) B) (- 134217728)) (>= (+ (* (- 2) C) B) 134217728))))
(let (($x90 (or (< (* (- 2) C) (- 101959200)) (> (* (- 2) C) 101959200) (<= (* (- 2) C) (- 134217728)) (>= (* (- 2) C) 134217728))))
(or $x90 $x25 $x19)))))
(check-sat)
