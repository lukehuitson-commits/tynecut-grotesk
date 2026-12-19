"""Map the added drawings and the directional quotation marks."""
import atmark, currency, punctuation, keyboard
modules={c:m for m,chars in ((atmark,'@'),(currency,'€$'),(punctuation,punctuation.marks),
                              (keyboard,keyboard.marks)) for c in chars}
def design(c,w,angle,edition='Default'):
    if c=='•' and edition=='Bridge':
        return punctuation.nut(w)
    return modules[c].design(c,w,angle)
