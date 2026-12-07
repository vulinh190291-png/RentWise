-- B1 editorial candidates, revision 1. All 30 are pending human review. No legal claims.
-- Only a new or specifically provisioned isolated Learning database; run without --force.
-- No answer data or account information is required.
SET NAMES utf8mb4;
CREATE TEMPORARY TABLE b1_guard (ok BOOLEAN NOT NULL CHECK (ok = TRUE));
INSERT INTO b1_guard VALUES (COALESCE(DATABASE() REGEXP '^rentwise_training_test_[a-z0-9_]+$', FALSE));
CREATE TEMPORARY TABLE b1_candidates LIKE training_case;
INSERT INTO b1_candidates
(id, topic, difficulty, clause_text, question, should_clarify, diagnosis_eligible, explanation, follow_up_question, active) VALUES
(1001, 'DEPOSIT_RETURN', 'EASY', '续租时，双方签了新合同。旧合同写押金三千元，新合同仍写三千元，转账栏为空，房东说沿用旧押金。', '旧押金是否已转入新合同，这一点需要进一步澄清吗？', TRUE, FALSE, '两张合同都列了金额，却没有把上次收款与这次应付款相抵。再转账可能造成重复付款。', '请双方把原收据编号、转入新合同的金额和本次还需支付的差额列在一起。', FALSE),
(1002, 'DEPOSIT_RETURN', 'EASY', '交还钥匙时双方签了交接单，约定押金二千元，扣除已确认的门卡补办费五十元，七天内将余款退回原付款账户。', '对于本次扣款、应退金额和收款账户，还需要进一步澄清吗？', FALSE, FALSE, '按这张单计算，应退一千九百五十元，退款期限和收款账户也有记录。判断仅针对这笔结算。', '拍下签字版交接单，到账后把银行记录与单据上的金额核对。', FALSE),
(1003, 'DEPOSIT_RETURN', 'MEDIUM', '搬出当日水费账单还没出。双方约定暂留部分押金，账单出来后多退少补，手写单没有金额和具体日期。', '水费预留的金额及结算日期是否需要进一步澄清？', TRUE, FALSE, '未出账的费用有待结算，但这张单没有区分先退的金额与预留金额，也没有最后核算日。', '能否分别写下先退多少、暂留上限、抄表读数和约定对账日？', FALSE),
(1004, 'DEPOSIT_RETURN', 'MEDIUM', '两名室友各付一半押金，退租单列明各自收款账户、应退份额和三日内原路退款，两人都签了字。', '退款应分到谁的账户，这一点还需要进一步澄清吗？', FALSE, FALSE, '原付款人、收款人和两笔份额已经对应，不需要从谁最后搬走来推测收款人。', '各自留好自己的付款凭证和签字单，确认两笔退款之和与结算总额相符。', FALSE),
(1005, 'DEPOSIT_RETURN', 'HARD', '看房时转给带看人五百元，收条只写保留房间。签约时出租方要求补足两千元押金，合同没提先前那笔钱。', '签约时能否抵扣先前交的五百元，是否需要进一步澄清？', TRUE, FALSE, '两笔钱的收款人和用途不同，保留房间的收条本身并未说明抵扣条件。', '先向双方核对代收关系、原款用途及抵扣金额，再决定是否补差。', FALSE),
(1006, 'DEPOSIT_RETURN', 'HARD', '入住清单附有旧木地板划痕照片。退租时双方逐图核对，把无新增损伤、无欠费、应退押金全额和返还日期写进同一张签字单。', '关于这处旧划痕是否从押金扣款，还需要进一步澄清吗？', FALSE, FALSE, '入住照片和本次签署的结算单指向同一处划痕，结算结果写明全额返还。', '保存带编号的原图及结算单，检查返还日期是否属于同一次交接。', FALSE),
(1007, 'EARLY_TERMINATION', 'EASY', '小陈要提前搬家，合同要求提前三十日书面通知。她只在群里和室友说了搬家计划，出租方没在群里。', '提前退租通知是否已送达约定对象，需要进一步澄清吗？', TRUE, FALSE, '通知室友解决的是合住安排，不能据此确认约定的通知对象收到书面通知。', '合同列出的接收人是谁，什么渠道可送达，何时取得收悉凭据？', FALSE),
(1008, 'EARLY_TERMINATION', 'EASY', '因工作调动提前离开，双方签字约定八月十五日交钥匙，租金计至当日，已付八月余款在交接后三日原路退还。', '仅就预付租金计到哪一天，还需要进一步澄清吗？', FALSE, FALSE, '补充约定明确了截止日、交接动作和余款的返还时间，可以据此核对账单。', '将已付账期、截止日和退款凭证放在同一份结算记录中。', FALSE),
(1009, 'EARLY_TERMINATION', 'MEDIUM', '租客找到愿意接住的人，房东在聊天里说可以带来看房。原合同未约定接替人的生效手续，租客准备立即交钥匙。', '新租客何时正式接替原租客，是否需要进一步澄清？', TRUE, FALSE, '允许看房和实际接替是两个节点，当前材料没有写明新租期开始与原租期结束的衔接。', '请三方确认原合同结束日、钥匙归属及交接日前后各自的付款人。', FALSE),
(1010, 'EARLY_TERMINATION', 'MEDIUM', '提前退租补充协议把通知期租金算到六月十日，六月十一日起停止计租，另列一次性协商补偿八百元，双方签字确认。', '本次结算如何区分通知期租金与一次性补偿，还需要进一步澄清吗？', FALSE, FALSE, '按日结算的租金有截止点，一次性补偿单独列项。可以分别核对，无须自己拆分一笔总额。', '把结算单两行与这两个项目逐一对应，检查有没有重复计费。', FALSE),
(1011, 'EARLY_TERMINATION', 'HARD', '合同到期前搬走，房东同意等新租客入住后停止计租；新租客计划周五运家具、周日签约、下周一拿钥匙。', '原租金在哪一天停止计算，需要进一步澄清吗？', TRUE, FALSE, '摆放物品、签约与接收钥匙分属三个时间点，本例没有约定用哪一个作为结算界线。', '将双方认可的停止计租日期及确认方式写下来，再核对新旧账期。', FALSE),
(1012, 'EARLY_TERMINATION', 'HARD', '整套合租的三人中一人搬走，三人和房东共同签了补充单，写明退出人、六月一日生效、原押金份额如何交接，以及余下两人的月租份额。', '哪位租客从何时退出、份额何时改变，还需要进一步澄清吗？', FALSE, FALSE, '补充单明确了参与人和生效时间，不必把一个人的搬家理解为整套房同时退租。', '每人留存签字版本，核对生效后的第一次转账是否与份额一致。', FALSE),
(1013, 'REPAIR_RESPONSIBILITY', 'EASY', '房间的电热水器突然失灵，合同让租客先联系指定维修点，墙上的电话已停用。租客想自己下单更换整台。', '新的报修渠道与是否允许直接更换设备，需要进一步澄清吗？', TRUE, FALSE, '指定联络方式失效，现有约定没有说明谁可决定更换设备，以及换机开支如何确认。', '先停止使用故障设备，向出租方核对有效联系人、处理安排和费用确认方式。', FALSE),
(1014, 'REPAIR_RESPONSIBILITY', 'EASY', '洗衣机报修单写明由出租方预约维修点，租客负责约入户时段。维修点先出报价，出租方确认并直接付款，双方已签收。', '谁来确认本次洗衣机维修报价并付款，还需要进一步澄清吗？', FALSE, FALSE, '预约、入户配合、报价确认与付款分别指明负责人，租客不必猜测是否需要垫付。', '在约定的时段保存维修单，核对单据是否为同一台洗衣机。', FALSE),
(1015, 'REPAIR_RESPONSIBILITY', 'MEDIUM', '交房时冰箱门封条已经开裂，双方拍照留档。数月后制冷变差，维修报价里同时列了封条和压缩机。', '两项维修费的原因及各自承担方式，需要进一步澄清吗？', TRUE, FALSE, '照片记录了封条的旧状，不能说明另一个部件的故障原因。分项判断比用一张照片解释整笔费用更稳妥。', '请维修方分项说明检测结果，再与入住清单、维修约定逐项核对。', FALSE),
(1016, 'REPAIR_RESPONSIBILITY', 'MEDIUM', '厨房水龙头需要更换，租客与出租方书面约定选二百元以内的同型号龙头，租客先垫付，发票发给出租方后三日内报销。', '就预算内更换同型号水龙头的垫付及报销流程，还需要进一步澄清吗？', FALSE, FALSE, '可购买的范围、垫付人、报销凭据和期限都已写明。超出约定预算则是另一项决定。', '保留型号、报价和发票，若现场需额外改管，先让双方确认新费用。', FALSE),
(1017, 'REPAIR_RESPONSIBILITY', 'HARD', '卧室天花板渗水，物业说可能来自楼上，房东请租客先找施工队修好再说，尚无现场检查记录。', '渗水查勘、修复范围及批准费用的人，是否需要进一步澄清？', TRUE, FALSE, '渗水位置不等于渗水来源。把查勘和后续修复分开记录，有助于避免对同一费用作不同理解。', '联系有权限的管理或维修人员查勘，记录发现时间并确认谁可批准下一步工作。', FALSE),
(1018, 'REPAIR_RESPONSIBILITY', 'HARD', '浴室排风扇由房东委派师傅周六更换。工单写明型号、含安装的价格、房东付款，住户仅负责在场开门及验收运转。', '住户在这次换排风扇时负责哪些事项，还需要进一步澄清吗？', FALSE, FALSE, '工单把付款和入户协助分开，验收运转只描述在场配合事项。', '核对完工单上的型号及维修人，另行新增的项目需重新确认。', FALSE),
(1019, 'COST_BEARING', 'EASY', '新租客搬入时，电表只有一张月初照片；上一位租客月中才搬离。账单按整月用量合计。', '本期应由新租客承担哪一段电费，是否需要进一步澄清？', TRUE, FALSE, '账单起止时间覆盖了两任住户。缺少交接读数或两方认可的分摊办法。', '与交接双方核对换住日期、交接读数及没有该读数时如何分摊。', FALSE),
(1020, 'COST_BEARING', 'EASY', '整租合同附件写明每季度物业费三百元由出租方直接缴纳；租客自己的宽带由租客自行签约缴费，两项均未计入月租。', '仅就宽带缴费对象和责任人，还需要进一步澄清吗？', FALSE, FALSE, '宽带按租客自己的服务合同付款，和出租方负责的物业费是单独两笔。', '查看宽带订单上的户名、套餐和缴费周期，分别保存两项票据。', FALSE),
(1021, 'COST_BEARING', 'MEDIUM', '合租房共用一块水表，室友约定均摊。本月一人十号搬出、一人十五号补位，清单只写按人数分。', '本月更换室友后的水费分摊办法，需要进一步澄清吗？', TRUE, FALSE, '有人员更替和空档，同一句按人数分可能指按月底人数，也可能按居住天数。', '先写清分摊期间、人数变化日和采用的计算方式，再结这一期账。', FALSE),
(1022, 'COST_BEARING', 'MEDIUM', '租客需要第二张门禁卡，物业报价单写工本费二十元不退、另收可退押金五十元，交回完好卡片即原路退还五十元。', '这笔七十元中哪些属于不可退成本、哪些可退，还需要进一步澄清吗？', FALSE, FALSE, '报价已把实际费用和暂占资金分列。若卡片按约退回，五十元对应返还而非新增消费。', '退卡时保留回执，与工本费票据分开核对。', FALSE),
(1023, 'COST_BEARING', 'HARD', '签约页写月租三千元包含管理服务，首期账单又出现每月一百元运营服务。两份材料没有说明两种服务有什么差别。', '管理服务与运营服务是否重复计费，需要进一步澄清吗？', TRUE, FALSE, '名称不同并不能证明服务不同；同样，也不能据此认定收费必定重复。具体服务和频率尚不清楚。', '请列出两项服务的项目、收款方、是否已含在租金中以及对应依据。', FALSE),
(1024, 'COST_BEARING', 'HARD', '住户选用包年网络，服务单列十二个月共六百元、起止日、一次付清，没有按月加收。两位室友书面同意各付三百元。', '两位室友本次各自承担多少宽带费，还需要进一步澄清吗？', FALSE, FALSE, '订单金额、结算周期和两人的本次份额都已确定，用量并不是这份协议的分摊依据。', '核对订单起止日和首次扣款，避免又按月重复列支。', FALSE),
(1025, 'BREACH_LIABILITY', 'EASY', '房租每月五日支付。合同写逾期每天按一定比例计付违约金，但比例栏空白。租客希望估算晚两天的金额。', '要据此计算迟付两天的金额，计算条件是否需要进一步澄清？', TRUE, FALSE, '缺少计算比例和对应基数。知道迟了多久，不等于掌握应按什么数量计算。', '补充确认比例、计费基数、起算点和是否约定上限。', FALSE),
(1026, 'BREACH_LIABILITY', 'EASY', '约定交房在三月一日，双方另签单子写明改为三月三日，以新日期核对是否迟交，原合同其他事项不变。', '核对本次交房有无迟延时，使用哪个约定日期还需要进一步澄清吗？', FALSE, FALSE, '补充单直接说明此事项以新日期核对。它没有改写其他事项，阅读时应把范围限定在交房。', '保留补充单及实际交钥匙记录，核对两份文件对应同一房间。', FALSE),
(1027, 'BREACH_LIABILITY', 'MEDIUM', '租客看到条款写未经同意改变室内设施须恢复原状。入住清单把可移走的书架和固定隔板都写成柜体，没有照片。', '书架是否在需要许可方可改动的设施范围内，需要进一步澄清吗？', TRUE, FALSE, '物件标识和安装状态不明，单凭柜体这一统称，难以判断双方指的是同一件设施。', '拍照标明位置，向出租方核对可移动物件及需要书面同意的改动。', FALSE),
(1028, 'BREACH_LIABILITY', 'MEDIUM', '双方约定遗失钥匙先书面通知，按实际补配凭证结算。退租单附一把钥匙的补配收据三十元，双方已勾选确认该笔结清。', '只就这一把钥匙的结算金额而言，还需要进一步澄清吗？', FALSE, FALSE, '合同和结算单均指向实际补配凭证；就本次结算而言，金额已有双方确认。', '保存收据和勾选后的结算单，核对钥匙数量是否一致。', FALSE),
(1029, 'BREACH_LIABILITY', 'HARD', '租客未按约带走家具。交接清单列搬运费四百元，另一张结算单对同一处理另列违约补偿，总额没有说明两项关系。', '搬运费与补偿款能否相加结算，需要进一步澄清吗？', TRUE, FALSE, '一个项目按服务支出列出，另一个按约定责任列出。是否抵扣、分别对应什么，需要先看双方约定。', '请列明每项的触发事件、费用明细及两项是并计还是相互抵扣。', FALSE),
(1030, 'BREACH_LIABILITY', 'HARD', '合同约定接到书面提醒后三日内移走占用公共通道的物品，本次双方记下周一十点收到提醒、周四十点前清走，并签了清场确认单。', '本次清场提醒的收悉时间和是否已清理，还需要进一步澄清吗？', FALSE, FALSE, '有明确的收悉和截止时间，又有清场记录，可直接核对这一次履行情况。无需凭印象补日期。', '将签字清场单和通知一并保存，确认记录列的是同一处通道。', FALSE);

START TRANSACTION;
-- An occupied ID must already contain the same draft; never overwrite a reviewed or edited item.
INSERT INTO b1_guard SELECT NOT EXISTS (
 SELECT 1 FROM b1_candidates s JOIN training_case t USING (id)
 WHERE NOT (s.topic=t.topic AND s.difficulty=t.difficulty AND BINARY s.clause_text=BINARY t.clause_text
  AND BINARY s.question=BINARY t.question AND s.should_clarify=t.should_clarify
  AND s.diagnosis_eligible=t.diagnosis_eligible AND BINARY s.explanation=BINARY t.explanation
  AND BINARY s.follow_up_question=BINARY t.follow_up_question AND s.active=t.active)
);
INSERT INTO training_case (id, topic, difficulty, clause_text, question, should_clarify, diagnosis_eligible, explanation, follow_up_question, active)
SELECT s.id,s.topic,s.difficulty,s.clause_text,s.question,s.should_clarify,s.diagnosis_eligible,s.explanation,s.follow_up_question,s.active
FROM b1_candidates s LEFT JOIN training_case t USING (id) WHERE t.id IS NULL;
COMMIT;
DROP TEMPORARY TABLE b1_candidates, b1_guard;
