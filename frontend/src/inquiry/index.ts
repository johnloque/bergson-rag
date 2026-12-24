// The inquiry of an agent, shown from its trace. These components take their data as props and send
// every click to `onOpen`: no router, no request, no state shared with the app. They can stand on a
// page or in a chat thread alike.
export { Said } from './bits'
export { InquiryAnswer } from './InquiryAnswer'
export { PassagePath } from './PassagePath'
export { QuestionTree } from './QuestionTree'
export { TermWindow } from './TermWindow'
export { branch, doorsOf, fr, longRef, pathOf } from './model'
export type { Analysed, Analysis, Inquiry, OnOpen, PassageText, Target } from './types'
