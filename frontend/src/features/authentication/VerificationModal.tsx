import { Link } from 'react-router-dom';
import { Modal } from '@/components/ui/Modal';
export function VerificationModal({isOpen, onClose}: {isOpen: boolean; onClose: () => void}) {
  return <Modal isOpen={isOpen} onClose={onClose} title="Institutional verification">
    <Link to="/login" onClick={onClose}>Sign in with your DAU Google account</Link>
  </Modal>;
}
