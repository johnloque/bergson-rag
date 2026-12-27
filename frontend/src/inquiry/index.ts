// The inquiry of an agent, shown from its trace. These components take their data as props and send
// every click to `onOpen`: no router, no request, no state shared with the app. They can stand on a
// page or in a chat thread alike.
export { Cite, Noted, Reference, Said } from './bits'
export { CallJournal } from './CallJournal'
export { AnswerDraft, InquiryAnswer } from './InquiryAnswer'
export { MarkedText, PassagePath } from './PassagePath'
export { QuestionTree } from './QuestionTree'
export { NoStart, StartsFrom } from './Start'
export { TermWindow } from './TermWindow'
export { branch, doorsOf, fr, pathOf } from './model'
export { refText, withReferences, type References } from './references'
export type { Analysed, Analysis, Inquiry, OnOpen, PassageText, Start, Target, TermView } from './types'
