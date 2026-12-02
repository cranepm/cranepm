import { textSecondary } from '../tokens';
import { WORK_CLASSES, WORK_CLASS_BORDER, WORK_CLASS_ROLE } from '../utils/workClass';
import { OWNER_ICONS } from './OwnerIcon';

/**
 * The calendar's key to the classes of work: for each class, the two cues a block carries, its border
 * swatch and its owner icon, then the role's name, "Human", "Attended agents", "Unattended agents".
 * The owner icons show a role, never a person's name.
 */
export default function ClassKey() {
  return (
    <>
      {WORK_CLASSES.map((c) => {
        const Icon = OWNER_ICONS[c];
        return (
          <span key={c} data-testid={`class-key-${c}`} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ width: '18px', height: '10px', borderWidth: '2px', borderStyle: WORK_CLASS_BORDER[c], borderColor: textSecondary, borderRadius: '2px' }} />
            <Icon data-testid={`class-key-icon-${c}`} data-work-class={c} aria-hidden size={13} color={textSecondary} strokeWidth={2}
              style={{ flexShrink: 0 }} />
            {WORK_CLASS_ROLE[c]}
          </span>
        );
      })}
    </>
  );
}
