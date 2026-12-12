These ProWeave sample files are from Anni Brown.


If a WRK file name ends in {digit}x then that is the number of patterns it contains
and the associated WIF files have the same name with " {index}" appended,
where index is 1-based and is in the order read_wrk reads them
(which, surprisingly, is the opposite order that ProWeave exported them).

The WIF files are as exported by ProWeave. However, I have made a few
changes that do not affect the cloth, in order to simplify my tests:

* Changed "Colors" to "Color" in the WARP and WEFT sections, thus fixing an error.
* If the WIF contains LIFTPLAN, TIEUP, and TREADLING sections, I have deleted the redundant sections,
  in order to allow me to directly compare those sections.
  Specifically: if tieup is the classic liftplan tieup (treadle N raises only shaft N)
  I deleted TIEUP and TREADLING; otherwise I deleted LIFTPLAN.
