// All icons of the app (001 T072, research.md §19). The ONLY file that imports lucide-react, each
// icon by name, so only these icons are in the built file. The exported names say what the icon
// means in our app; the library's names stay in this file.
// Every icon is only decoration: aria-hidden, and focusable="false" so older browsers never Tab
// into it. The text next to it, or the aria-label of a header button, is the name. It takes the
// text colour (currentColor). The rules for its place are in styles.css (.icon).
// e.g. <NewIcon />New Account    <AccountsIcon size={20} />

import {
  ArrowLeft,
  ArrowRight,
  BookUser,
  BuildingComplex,
  Check,
  ChevronDown,
  ChevronUp,
  GripVertical,
  Handshake,
  House,
  KeyRound,
  ListChecks,
  LogOut,
  Mail,
  MapPin,
  Menu,
  NotebookPen,
  Pencil,
  Phone,
  Plus,
  Save,
  Search,
  StickyNote,
  Trash,
  UserPlus,
  UserRound,
  Users,
  X,
} from 'lucide-react'

function makeIcon(LibraryIcon, defaultSize = 16) {
  return function Icon({ size = defaultSize }) {
    return <LibraryIcon className="icon" size={size} aria-hidden="true" focusable="false" />
  }
}

// The header (§17)
export const MenuIcon = makeIcon(Menu, 24)
export const PersonIcon = makeIcon(UserRound, 20)
export const LogOutIcon = makeIcon(LogOut, 20)

// The menu; the kinds of records also at section headings and in empty lists
export const HomeIcon = makeIcon(House)
export const LeadsIcon = makeIcon(UserPlus)
export const AccountsIcon = makeIcon(BuildingComplex)
export const ContactsIcon = makeIcon(BookUser)
export const OpportunitiesIcon = makeIcon(Handshake)
export const UsersIcon = makeIcon(Users)
export const PasswordIcon = makeIcon(KeyRound)
export const ActivitiesIcon = makeIcon(ListChecks)

// Buttons
export const NewIcon = makeIcon(Plus)
export const EditIcon = makeIcon(Pencil)
export const DeleteIcon = makeIcon(Trash)
export const SaveIcon = makeIcon(Save)
export const SearchIcon = makeIcon(Search)
export const FillInIcon = makeIcon(NotebookPen) // "Fill in with AI" (008)

// The quiet panel (009 E10): only the icon is shown, the name is the aria-label and the tooltip
export const MakeSmallIcon = makeIcon(ChevronDown, 20)
export const OpenPanelIcon = makeIcon(ChevronUp, 20)
export const MoveLeftIcon = makeIcon(ArrowLeft, 20)
export const MoveRightIcon = makeIcon(ArrowRight, 20)
export const GripIcon = makeIcon(GripVertical) // the sign for dragging, not a button

// The stage bar (012): inside the dots, the name of the stage is below; on a phone ✕ is before the name, and the arrow
// is on "Other stages"
export const FinishedIcon = makeIcon(Check, 14)
export const EndMarkIcon = makeIcon(X, 14)
export const OpenListIcon = makeIcon(ChevronDown)

// The types of an Activity; VisitIcon also on "Prepare me for a visit" (008)
export const CallIcon = makeIcon(Phone)
export const VisitIcon = makeIcon(MapPin)
export const EmailIcon = makeIcon(Mail)
export const NoteIcon = makeIcon(StickyNote)
